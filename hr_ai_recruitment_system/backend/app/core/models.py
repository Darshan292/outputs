from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass
class JobRequirement:
    client: str
    role_title: str
    headcount: int
    budget_lpa: float
    location: str
    contract_length: str
    min_experience: float
    required_skills: list[str]
    preferred_skills: list[str]
    required_certifications: list[str]
    preferred_domain: list[str]
    assets_required: list[str]
    start_window_days: int
    selection_process: list[str]
    raw_text: str


@dataclass
class ExtractedProfile:
    candidate_label: str
    total_experience: float
    current_location: str
    skills: list[str]
    certifications: list[str]
    domains: list[str]
    rate_lpa: float
    availability_days: int
    summary: str
    evidence: dict[str, str] = field(default_factory=dict)


@dataclass
class Candidate:
    candidate_id: str
    source_file: str
    pii: dict[str, list[str]]
    masked_text: str
    extracted: ExtractedProfile
    stage: str = "Resume Bank"
    comments: list[dict[str, str]] = field(default_factory=list)
    score: float = 0.0
    score_breakdown: dict[str, float] = field(default_factory=dict)
    risks: list[str] = field(default_factory=list)
    recommendation: str = "Not ranked"
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat() + "Z")

    @property
    def display_name(self) -> str:
        return (self.pii.get("names") or [self.extracted.candidate_label])[0]

    def to_dict(self, reveal_pii: bool = False) -> dict[str, Any]:
        data = {
            "candidate_id": self.candidate_id,
            "display_name": self.display_name,
            "source_file": self.source_file,
            "masked_text": self.masked_text,
            "extracted": self.extracted.__dict__,
            "stage": self.stage,
            "comments": self.comments,
            "score": round(self.score, 2),
            "score_breakdown": {k: round(v, 2) for k, v in self.score_breakdown.items()},
            "risks": self.risks,
            "recommendation": self.recommendation,
            "created_at": self.created_at,
        }
        if reveal_pii:
            data["pii"] = self.pii
        return data


@dataclass
class InterviewEvent:
    candidate_id: str
    stage: str
    interviewer: str
    scheduled_for: str
    notes: str
