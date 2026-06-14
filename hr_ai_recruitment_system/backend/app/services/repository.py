from __future__ import annotations

import hashlib
from datetime import datetime, timedelta
from pathlib import Path

from backend.app.ai.llm import LLMExtractor
from backend.app.ai.ranker import HybridCandidateRanker
from backend.app.ai.requirement import extract_requirement
from backend.app.core.models import Candidate, InterviewEvent, JobRequirement
from backend.app.data.defaults import DEFAULT_REQUIREMENT
from backend.app.services.parser import ResumeParser
from backend.app.services.pii import PIIMasker


class TalentRepository:
    def __init__(self, resume_dir: Path) -> None:
        self.resume_dir = resume_dir
        self.parser = ResumeParser()
        self.masker = PIIMasker()
        self.extractor = LLMExtractor()
        self.ranker = HybridCandidateRanker()
        self.requirement: JobRequirement = extract_requirement(DEFAULT_REQUIREMENT)
        self.candidates: list[Candidate] = []
        self.interviews: list[InterviewEvent] = []
        self.activities: list[str] = ["System initialized with default enterprise requisition."]

    def ingest_resumes(self) -> list[Candidate]:
        self.candidates = []
        supported = {".txt", ".pdf", ".docx", ".rtf", ".md"}
        for path in sorted(self.resume_dir.iterdir()):
            if path.suffix.lower() not in supported:
                continue
            raw = self.parser.parse_file(path)
            masked, pii = self.masker.mask(raw)
            extracted = self.extractor.extract_profile(masked)
            candidate_id = hashlib.sha1(str(path).encode("utf-8")).hexdigest()[:12]
            self.candidates.append(Candidate(
                candidate_id=candidate_id,
                source_file=path.name,
                pii=pii,
                masked_text=masked,
                extracted=extracted,
            ))
        self.activities.insert(0, f"Ingested {len(self.candidates)} resumes with PII masking and AI extraction.")
        self.rank_candidates()
        return self.candidates

    def update_requirement(self, raw_text: str) -> JobRequirement:
        self.requirement = extract_requirement(raw_text)
        self.activities.insert(0, f"Updated requisition for {self.requirement.role_title}.")
        self.rank_candidates()
        return self.requirement

    def rank_candidates(self) -> list[Candidate]:
        self.candidates = self.ranker.rank(self.requirement, self.candidates)
        for candidate in self.candidates:
            if candidate.score >= 65 and candidate.stage == "Resume Bank":
                candidate.stage = "Shortlisted"
        if self.candidates:
            self.activities.insert(0, f"Hybrid AI ranking completed. Top score {self.candidates[0].score:.1f}.")
        return self.candidates

    def get_candidate(self, candidate_id: str) -> Candidate:
        for candidate in self.candidates:
            if candidate.candidate_id == candidate_id:
                return candidate
        raise KeyError(candidate_id)

    def move_stage(self, candidate_id: str, stage: str) -> Candidate:
        candidate = self.get_candidate(candidate_id)
        candidate.stage = stage
        self.activities.insert(0, f"{candidate.display_name} moved to {stage}.")
        return candidate

    def add_comment(self, candidate_id: str, author: str, text: str) -> Candidate:
        candidate = self.get_candidate(candidate_id)
        candidate.comments.insert(0, {
            "author": author or "Recruiter",
            "text": text,
            "created_at": datetime.utcnow().isoformat() + "Z",
        })
        self.activities.insert(0, f"Comment added for {candidate.display_name}.")
        return candidate

    def schedule_interview(self, candidate_id: str, stage: str, interviewer: str) -> InterviewEvent:
        candidate = self.get_candidate(candidate_id)
        if candidate.stage == "Shortlisted":
            candidate.stage = "Screening"
        event = InterviewEvent(
            candidate_id=candidate_id,
            stage=stage or candidate.stage,
            interviewer=interviewer or "Workday Panel",
            scheduled_for=(datetime.utcnow() + timedelta(days=2)).isoformat() + "Z",
            notes="Calendar integration payload prepared. Human confirmation required before sending.",
        )
        self.interviews.append(event)
        candidate.comments.insert(0, {
            "author": "System",
            "text": f"Interview scheduled for {event.stage} with {event.interviewer}.",
            "created_at": datetime.utcnow().isoformat() + "Z",
        })
        self.activities.insert(0, f"Interview prepared for {candidate.display_name}.")
        return event
