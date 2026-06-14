from __future__ import annotations

import re

from backend.app.core.models import JobRequirement


KNOWN_SKILLS = [
    "Workday HCM", "Core HR", "Absence", "Time Tracking", "EIB", "Studio",
    "Calculated Fields", "Integrations", "Tenant Configuration", "UAT",
    "Production Support", "Discovery Workshops", "Security", "Reports",
    "REST", "SOAP", "Workday Recruiting", "Compensation"
]


def extract_requirement(raw_text: str) -> JobRequirement:
    def find(pattern: str, default: str = "") -> str:
        match = re.search(pattern, raw_text, re.I)
        return match.group(1).strip() if match else default

    role = find(r"role\s*:\s*(.+)", "Senior Workday HCM Consultant")
    client = find(r"client\s*:\s*(.+)", "Enterprise Client")
    location = find(r"location\s*:\s*(.+)", "Hybrid")
    contract = find(r"contract length\s*:\s*(.+)", "12 months")
    headcount_match = re.search(r"(?:headcount|assets|required|resources?)\D+(\d+)", raw_text, re.I)
    budget_match = re.search(r"(?:budget|cap|rate)\D+(?:inr|rs|usd)?\s*(\d+(?:\.\d+)?)", raw_text, re.I)
    exp_match = re.search(r"(\d+(?:\.\d+)?)\+?\s*years?", raw_text, re.I)
    days_match = re.search(r"within\s+(\d+)\s+days", raw_text, re.I)

    lower = raw_text.lower()
    skills = [skill for skill in KNOWN_SKILLS if skill.lower() in lower]
    certs = []
    if "workday hcm certification" in lower or "hcm certified" in lower:
        certs.append("Workday HCM Certified")
    if "integration certification" in lower:
        certs.append("Workday Integration Certified")

    domains = [d for d in ["Healthcare", "Insurance", "Banking", "Retail", "Technology"] if d.lower() in lower]
    assets = [a.strip() for a in re.split(r",|;", find(r"assets required\s*:\s*(.+)", "")) if a.strip()]
    selection = [s.strip() for s in re.split(r",|;", find(r"selection process\s*:\s*(.+)", "")) if s.strip()]

    return JobRequirement(
        client=client,
        role_title=role,
        headcount=int(headcount_match.group(1)) if headcount_match else 1,
        budget_lpa=float(budget_match.group(1)) if budget_match else 38.0,
        location=location,
        contract_length=contract,
        min_experience=float(exp_match.group(1)) if exp_match else 6.0,
        required_skills=skills or ["Workday HCM", "Core HR"],
        preferred_skills=["Discovery Workshops", "Security", "Reports"],
        required_certifications=certs or ["Workday HCM Certified"],
        preferred_domain=domains or ["Healthcare"],
        assets_required=assets or ["Laptop", "VPN", "Workday sandbox access", "Client email"],
        start_window_days=int(days_match.group(1)) if days_match else 30,
        selection_process=selection or ["Recruiter screen", "Technical panel", "Client round", "Commercial approval"],
        raw_text=raw_text,
    )

