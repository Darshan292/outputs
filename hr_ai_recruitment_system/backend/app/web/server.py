from __future__ import annotations

import cgi
import json
import mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from backend.app.core.config import FRONTEND_DIR, RESUME_DIR
from backend.app.services.job_description import generate_job_description
from backend.app.services.repository import TalentRepository
from backend.app.services.uploads import ResumeUploadManager


REPOSITORY = TalentRepository(RESUME_DIR)
UPLOADS = ResumeUploadManager(RESUME_DIR)


class TalentRequestHandler(BaseHTTPRequestHandler):
    server_version = "TalentOSAI/1.0"

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path.startswith("/api/"):
            self._handle_api_get(parsed.path, parse_qs(parsed.query))
            return
        self._serve_static(parsed.path)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        try:
            if parsed.path == "/api/resumes/upload":
                self._handle_upload()
                return

            body = self._read_json()
            if parsed.path == "/api/resumes/ingest":
                data = [c.to_dict() for c in REPOSITORY.ingest_resumes()]
                self._json({"candidates": data, "activities": REPOSITORY.activities})
            elif parsed.path == "/api/match":
                data = [c.to_dict() for c in REPOSITORY.rank_candidates()]
                self._json({"candidates": data, "activities": REPOSITORY.activities})
            elif parsed.path == "/api/requirements":
                req = REPOSITORY.update_requirement(body.get("raw_text", ""))
                self._json({"requirement": req.__dict__, "job_description": generate_job_description(req)})
            elif parsed.path.startswith("/api/candidates/") and parsed.path.endswith("/stage"):
                candidate_id = parsed.path.split("/")[3]
                candidate = REPOSITORY.move_stage(candidate_id, body.get("stage", "Screening"))
                self._json({"candidate": candidate.to_dict()})
            elif parsed.path.startswith("/api/candidates/") and parsed.path.endswith("/comments"):
                candidate_id = parsed.path.split("/")[3]
                candidate = REPOSITORY.add_comment(candidate_id, body.get("author", "Recruiter"), body.get("text", ""))
                self._json({"candidate": candidate.to_dict()})
            elif parsed.path.startswith("/api/candidates/") and parsed.path.endswith("/schedule"):
                candidate_id = parsed.path.split("/")[3]
                event = REPOSITORY.schedule_interview(candidate_id, body.get("stage", ""), body.get("interviewer", ""))
                self._json({"interview": event.__dict__, "candidate": REPOSITORY.get_candidate(candidate_id).to_dict()})
            else:
                self._json({"error": "Not found"}, status=404)
        except Exception as exc:
            self._json({"error": str(exc)}, status=500)

    def _handle_api_get(self, path: str, query: dict[str, list[str]]) -> None:
        if path == "/api/health":
            self._json({"ok": True, "service": "TalentOS AI"})
        elif path == "/api/state":
            reveal = query.get("reveal_pii", ["false"])[0].lower() == "true"
            self._json({
                "requirement": REPOSITORY.requirement.__dict__,
                "job_description": generate_job_description(REPOSITORY.requirement),
                "candidates": [c.to_dict(reveal_pii=reveal) for c in REPOSITORY.candidates],
                "interviews": [i.__dict__ for i in REPOSITORY.interviews],
                "activities": REPOSITORY.activities,
            })
        elif path == "/api/requirements/default":
            self._json({
                "requirement": REPOSITORY.requirement.__dict__,
                "job_description": generate_job_description(REPOSITORY.requirement),
            })
        elif path.startswith("/api/candidates/") and path.endswith("/resume"):
            candidate_id = path.split("/")[3]
            self._send_candidate_resume(candidate_id)
        elif path.startswith("/api/candidates/"):
            candidate_id = path.split("/")[3]
            reveal = query.get("reveal_pii", ["false"])[0].lower() == "true"
            self._json({"candidate": REPOSITORY.get_candidate(candidate_id).to_dict(reveal_pii=reveal)})
        else:
            self._json({"error": "Not found"}, status=404)

    def _serve_static(self, path: str) -> None:
        if path in {"", "/"}:
            file_path = FRONTEND_DIR / "index.html"
        else:
            file_path = (FRONTEND_DIR / path.lstrip("/")).resolve()
            if not str(file_path).startswith(str(FRONTEND_DIR.resolve())):
                self._json({"error": "Forbidden"}, status=403)
                return
        if not file_path.exists() or not file_path.is_file():
            self._json({"error": "Not found"}, status=404)
            return
        content_type = mimetypes.guess_type(str(file_path))[0] or "application/octet-stream"
        data = file_path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", "0") or 0)
        if not length:
            return {}
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def _handle_upload(self) -> None:
        content_type = self.headers.get("Content-Type", "")
        if "multipart/form-data" not in content_type:
            self._json({"error": "Expected multipart/form-data"}, status=400)
            return

        form = cgi.FieldStorage(
            fp=self.rfile,
            headers=self.headers,
            environ={
                "REQUEST_METHOD": "POST",
                "CONTENT_TYPE": content_type,
                "CONTENT_LENGTH": self.headers.get("Content-Length", "0"),
            },
        )
        fields = form["resumes"] if "resumes" in form else []
        if not isinstance(fields, list):
            fields = [fields]

        saved: list[str] = []
        for field in fields:
            if not getattr(field, "filename", ""):
                continue
            saved.extend(UPLOADS.save_upload(field.filename, field.file.read()))

        if not saved:
            self._json({"error": "No supported resume files were uploaded"}, status=400)
            return

        REPOSITORY.activities.insert(0, f"Uploaded {len(saved)} resume file(s): {', '.join(saved[:5])}.")
        candidates = [c.to_dict() for c in REPOSITORY.ingest_resumes()]
        self._json({"saved_files": saved, "candidates": candidates, "activities": REPOSITORY.activities})

    def _send_candidate_resume(self, candidate_id: str) -> None:
        candidate = REPOSITORY.get_candidate(candidate_id)
        path = (RESUME_DIR / candidate.source_file).resolve()
        if not str(path).startswith(str(RESUME_DIR.resolve())) or not path.exists():
            self._json({"error": "Resume file not found"}, status=404)
            return
        content_type = mimetypes.guess_type(str(path))[0] or "application/octet-stream"
        data = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Content-Disposition", f'attachment; filename="{path.name}"')
        self.end_headers()
        self.wfile.write(data)

    def _json(self, payload: dict, status: int = 200) -> None:
        data = json.dumps(payload, default=str).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, format: str, *args: object) -> None:
        return


def create_server(host: str, port: int) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, port), TalentRequestHandler)
