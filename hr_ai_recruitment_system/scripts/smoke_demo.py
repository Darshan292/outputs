from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.app.core.config import RESUME_DIR
from backend.app.services.repository import TalentRepository


def main() -> None:
    repo = TalentRepository(RESUME_DIR)
    repo.ingest_resumes()
    for idx, candidate in enumerate(repo.candidates[:5], start=1):
        profile = candidate.extracted
        print(f"{idx}. {candidate.display_name} | score={candidate.score:.1f} | {profile.total_experience} yrs | {profile.rate_lpa} LPA | {candidate.recommendation}")
        print(f"   risks: {candidate.risks or ['none']}")


if __name__ == "__main__":
    main()
