from __future__ import annotations

from backend.app.ai.vectorizer import TfidfVectorizer, cosine_similarity
from backend.app.core.models import Candidate, JobRequirement


class HybridCandidateRanker:
    def rank(self, requirement: JobRequirement, candidates: list[Candidate]) -> list[Candidate]:
        documents = [self._candidate_document(c) for c in candidates]
        requirement_doc = self._requirement_document(requirement)
        vectorizer = TfidfVectorizer()
        matrix = vectorizer.fit_transform(documents)
        req_vector = vectorizer.transform([requirement_doc])[0] if candidates else []
        semantic_scores = cosine_similarity(matrix, req_vector)

        for idx, candidate in enumerate(candidates):
            semantic = float(semantic_scores[idx]) if len(semantic_scores) else 0.0
            breakdown, risks = self._structured_score(requirement, candidate, semantic)
            candidate.score_breakdown = breakdown
            candidate.score = sum(breakdown.values())
            candidate.risks = risks
            candidate.recommendation = self._recommend(candidate)
        return sorted(candidates, key=lambda c: c.score, reverse=True)

    def _structured_score(self, req: JobRequirement, candidate: Candidate, semantic: float) -> tuple[dict[str, float], list[str]]:
        profile = candidate.extracted
        lower_skills = {skill.lower() for skill in profile.skills}
        required_hits = [skill for skill in req.required_skills if skill.lower() in lower_skills]
        preferred_hits = [skill for skill in req.preferred_skills if skill.lower() in lower_skills]

        skill_score = (len(required_hits) / max(len(req.required_skills), 1)) * 30
        preferred_score = min(len(preferred_hits) / max(len(req.preferred_skills), 1), 1) * 5
        semantic_score = min(max(semantic, 0), 1) * 18
        experience_score = min(profile.total_experience / max(req.min_experience, 1), 1) * 13
        budget_score = self._budget_score(req.budget_lpa, profile.rate_lpa) * 10
        cert_score = self._cert_score(req, profile.certifications) * 10
        domain_score = self._domain_score(req, profile.domains) * 7
        availability_score = self._availability_score(req.start_window_days, profile.availability_days) * 7

        risks: list[str] = []
        if len(required_hits) < max(1, int(len(req.required_skills) * 0.55)):
            missing = [s for s in req.required_skills if s.lower() not in lower_skills]
            risks.append("Critical skill gaps: " + ", ".join(missing[:5]))
        if profile.total_experience < req.min_experience:
            risks.append(f"Experience below floor: {profile.total_experience} < {req.min_experience}")
        if profile.rate_lpa and profile.rate_lpa > req.budget_lpa:
            risks.append(f"Budget exception: {profile.rate_lpa} LPA > {req.budget_lpa} LPA")
        if req.required_certifications and not self._cert_score(req, profile.certifications):
            risks.append("Required certification not evidenced")
        if profile.availability_days > req.start_window_days:
            risks.append(f"Notice period risk: {profile.availability_days} days")

        return {
            "required_skills": skill_score,
            "preferred_skills": preferred_score,
            "semantic_similarity": semantic_score,
            "experience": experience_score,
            "budget": budget_score,
            "certification": cert_score,
            "domain": domain_score,
            "availability": availability_score,
        }, risks

    def _candidate_document(self, candidate: Candidate) -> str:
        profile = candidate.extracted
        return " ".join([
            profile.summary,
            " ".join(profile.skills),
            " ".join(profile.certifications),
            " ".join(profile.domains),
            f"{profile.total_experience} years {profile.rate_lpa} lpa {profile.availability_days} days",
        ])

    def _requirement_document(self, req: JobRequirement) -> str:
        return " ".join([
            req.raw_text,
            " ".join(req.required_skills),
            " ".join(req.preferred_skills),
            " ".join(req.required_certifications),
            " ".join(req.preferred_domain),
        ])

    def _budget_score(self, budget: float, rate: float) -> float:
        if not rate:
            return 0.35
        if rate <= budget:
            return 1.0
        return max(0.0, 1 - ((rate - budget) / max(budget, 1)))

    def _cert_score(self, req: JobRequirement, certifications: list[str]) -> float:
        if not req.required_certifications:
            return 1.0
        cert_text = " ".join(certifications).lower()
        for cert in req.required_certifications:
            if cert.lower() in cert_text:
                return 1.0
        if "workday" in cert_text:
            return 0.55
        return 0.0

    def _domain_score(self, req: JobRequirement, domains: list[str]) -> float:
        if not req.preferred_domain:
            return 1.0
        candidate_domains = {d.lower() for d in domains}
        return 1.0 if any(d.lower() in candidate_domains for d in req.preferred_domain) else 0.45

    def _availability_score(self, start_window: int, availability: int) -> float:
        if availability <= start_window:
            return 1.0
        return max(0.0, 1 - ((availability - start_window) / max(start_window, 1)))

    def _recommend(self, candidate: Candidate) -> str:
        if candidate.score >= 78 and not any("Critical skill" in r for r in candidate.risks):
            return "Advance to technical and client rounds"
        if candidate.score >= 65:
            return "Recruiter validation required before client submission"
        if candidate.score >= 50:
            return "Hold as backup; resolve gaps first"
        return "Do not advance for this requisition"

