from __future__ import annotations

import re
import zipfile
from pathlib import Path


SUPPORTED_RESUME_EXTENSIONS = {".txt", ".pdf", ".docx", ".rtf", ".md"}
UPLOAD_EXTENSIONS = SUPPORTED_RESUME_EXTENSIONS | {".zip"}
SAFE_NAME_RE = re.compile(r"[^A-Za-z0-9._-]+")


def safe_filename(filename: str) -> str:
    cleaned = SAFE_NAME_RE.sub("_", Path(filename).name).strip("._")
    return cleaned or "resume.txt"


class ResumeUploadManager:
    def __init__(self, resume_dir: Path) -> None:
        self.resume_dir = resume_dir
        self.resume_dir.mkdir(parents=True, exist_ok=True)

    def save_upload(self, filename: str, content: bytes) -> list[str]:
        safe_name = safe_filename(filename)
        suffix = Path(safe_name).suffix.lower()
        if suffix not in UPLOAD_EXTENSIONS:
            raise ValueError(f"Unsupported upload type: {suffix}")
        if suffix == ".zip":
            zip_path = self._unique_path(safe_name)
            zip_path.write_bytes(content)
            extracted = self.extract_zip(zip_path)
            zip_path.unlink(missing_ok=True)
            return extracted
        path = self._unique_path(safe_name)
        path.write_bytes(content)
        return [path.name]

    def extract_zip(self, zip_path: Path) -> list[str]:
        extracted: list[str] = []
        with zipfile.ZipFile(zip_path) as archive:
            for member in archive.infolist():
                if member.is_dir():
                    continue
                member_name = safe_filename(member.filename)
                suffix = Path(member_name).suffix.lower()
                if suffix not in SUPPORTED_RESUME_EXTENSIONS:
                    continue
                target = self._unique_path(member_name)
                with archive.open(member) as source:
                    target.write_bytes(source.read())
                extracted.append(target.name)
        if not extracted:
            raise ValueError("ZIP did not contain supported resume files")
        return extracted

    def _unique_path(self, filename: str) -> Path:
        base = Path(filename).stem
        suffix = Path(filename).suffix
        candidate = self.resume_dir / filename
        index = 2
        while candidate.exists():
            candidate = self.resume_dir / f"{base}_{index}{suffix}"
            index += 1
        return candidate

