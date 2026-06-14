from __future__ import annotations

import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.app.ai.requirement import extract_requirement
from backend.app.ai.ranker import HybridCandidateRanker
from backend.app.core.config import RESUME_DIR
from backend.app.data.defaults import DEFAULT_REQUIREMENT
from backend.app.services.pii import PIIMasker
from backend.app.services.repository import TalentRepository
from backend.app.services.uploads import ResumeUploadManager


class TalentPipelineTests(unittest.TestCase):
    def test_pii_masking_redacts_personal_fields(self) -> None:
        text = """Name: John Example
Email: john@example.com
Phone: +91 99999 11111
Location: Bengaluru
Workday HCM consultant."""
        masked, pii = PIIMasker().mask(text)
        self.assertIn("EMAIL_1", masked)
        self.assertIn("PHONE_1", masked)
        self.assertNotIn("john@example.com", masked)
        self.assertIn("john@example.com", pii["emails"])

    def test_ingest_resumes_extracts_profiles(self) -> None:
        repo = TalentRepository(RESUME_DIR)
        candidates = repo.ingest_resumes()
        self.assertGreaterEqual(len(candidates), 8)
        self.assertTrue(all(c.masked_text for c in candidates))
        self.assertTrue(any("Workday HCM" in c.extracted.skills for c in candidates))
        self.assertTrue(all("@" not in c.masked_text for c in candidates))

    def test_hybrid_ranking_prefers_strong_workday_candidate(self) -> None:
        repo = TalentRepository(RESUME_DIR)
        repo.ingest_resumes()
        top = repo.candidates[0]
        self.assertIn(top.source_file, {"aarav_menon_workday_hcm.txt", "meera_thomas_workday_lead.txt"})
        self.assertIn(top.display_name, {"Aarav Menon", "Meera Thomas"})
        self.assertGreater(top.score, 75)
        self.assertIn("Advance", top.recommendation)

    def test_non_workday_candidate_is_penalized(self) -> None:
        repo = TalentRepository(RESUME_DIR)
        repo.ingest_resumes()
        owen = next(c for c in repo.candidates if c.source_file == "owen_patel_successfactors.txt")
        self.assertLess(owen.score, 60)
        self.assertTrue(any("Critical skill" in risk for risk in owen.risks))

    def test_requirement_parser_extracts_budget_and_skills(self) -> None:
        req = extract_requirement(DEFAULT_REQUIREMENT)
        self.assertEqual(req.role_title, "Senior Workday HCM Consultant")
        self.assertEqual(req.budget_lpa, 38)
        self.assertIn("Workday HCM", req.required_skills)
        self.assertIn("Healthcare", req.preferred_domain)

    def test_workflow_comment_and_schedule(self) -> None:
        repo = TalentRepository(RESUME_DIR)
        repo.ingest_resumes()
        candidate_id = repo.candidates[0].candidate_id
        repo.add_comment(candidate_id, "Recruiter", "Strong panel fit.")
        event = repo.schedule_interview(candidate_id, "Technical", "Workday Panel")
        candidate = repo.get_candidate(candidate_id)
        self.assertEqual(event.stage, "Technical")
        self.assertTrue(candidate.comments)

    def test_upload_manager_saves_single_resume(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            manager = ResumeUploadManager(Path(tmp))
            saved = manager.save_upload("Uploaded Resume.txt", b"Name: Upload Person\nWorkday HCM\n")
            self.assertEqual(len(saved), 1)
            self.assertTrue((Path(tmp) / saved[0]).exists())
            self.assertTrue(saved[0].endswith(".txt"))

    def test_upload_manager_extracts_zip_resumes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            zip_path = Path(tmp) / "batch.zip"
            with zipfile.ZipFile(zip_path, "w") as archive:
                archive.writestr("candidate_one.txt", "Name: Candidate One\nWorkday HCM\n")
                archive.writestr("../unsafe.exe", "bad")
                archive.writestr("nested/candidate_two.txt", "Name: Candidate Two\nCore HR\n")
            manager = ResumeUploadManager(Path(tmp) / "resumes")
            saved = manager.save_upload("batch.zip", zip_path.read_bytes())
            self.assertEqual(len(saved), 2)
            self.assertTrue(all((Path(tmp) / "resumes" / name).exists() for name in saved))
            self.assertTrue(all(name.endswith(".txt") for name in saved))


if __name__ == "__main__":
    unittest.main()
