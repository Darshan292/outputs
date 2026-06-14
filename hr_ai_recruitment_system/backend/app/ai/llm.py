from __future__ import annotations

import json
import os
import re
import urllib.request

from backend.app.core.models import ExtractedProfile


SKILLS = [
    "Workday HCM", "Core HR", "Absence", "Time Tracking", "EIB", "Studio",
    "Calculated Fields", "Integrations", "Tenant Configuration", "UAT",
    "Production Support", "Discovery", "Security", "Reports", "REST", "SOAP",
    "Workday Recruiting", "Compensation", "SAP SuccessFactors", "Employee Central"
]
DOMAINS = ["Healthcare", "Insurance", "Banking", "Retail", "Technology", "Manufacturing"]


class LLMExtractor:
    def extract_profile(self, masked_resume_text: str) -> ExtractedProfile:
        if os.environ.get("OPENAI_API_KEY"):
            try:
                return self._extract_with_openai(masked_resume_text)
            except Exception:
                return self._extract_local(masked_resume_text)
        return self._extract_local(masked_resume_text)

    def _extract_with_openai(self, masked_resume_text: str) -> ExtractedProfile:
        prompt = (
            "Extract structured recruiting facts from this masked resume. "
            "Return strict JSON with keys: candidate_label,total_experience,current_location,"
            "skills,certifications,domains,rate_lpa,availability_days,summary,evidence. "
            "Do not infer personal identity from placeholders.\n\n"
            + masked_resume_text[:12000]
        )
        payload = {
            "model": os.environ.get("OPENAI_MODEL", "gpt-4.1-mini"),
            "messages": [
                {"role": "system", "content": "You are an enterprise recruiting data extraction engine."},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.0,
            "response_format": {"type": "json_object"},
        }
        request = urllib.request.Request(
            "https://api.openai.com/v1/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=30) as response:
            data = json.loads(response.read().decode("utf-8"))
        content = data["choices"][0]["message"]["content"]
        parsed = json.loads(content)
        return ExtractedProfile(**parsed)

    def _extract_local(self, text: str) -> ExtractedProfile:
        lower = text.lower()
        skills = [skill for skill in SKILLS if skill.lower() in lower]
        domains = [domain for domain in DOMAINS if domain.lower() in lower]
        certifications = []
        if "workday hcm certified" in lower or "workday hcm certification" in lower:
            certifications.append("Workday HCM Certified")
        if "workday integration certified" in lower or "integration certification" in lower:
            certifications.append("Workday Integration Certified")
        if "sap ec certified" in lower:
            certifications.append("SAP EC Certified")

        exp = self._first_float(r"(\d+(?:\.\d+)?)\+?\s*years?", text, 0.0)
        rate = self._first_float(r"(?:rate|salary|budget|ctc)\D{0,20}(\d+(?:\.\d+)?)\s*(?:lpa|lakhs|lakh)", text, 0.0)
        if not rate:
            rate = self._first_float(r"expected\D{0,20}(\d+(?:\.\d+)?)", text, 0.0)
        availability = int(self._first_float(r"(?:notice|available|availability)\D{0,30}(\d+)\s*days?", text, 30))
        if "immediate" in lower:
            availability = 0
        location_match = re.search(r"(?:location|based in)\s*[:\-]?\s*([A-Za-z ,]+)", text, re.I)
        label_match = re.search(r"NAME_\d+", text)

        summary_lines = [line.strip() for line in text.splitlines() if line.strip()]
        summary = " ".join(summary_lines[:5])[:550]

        return ExtractedProfile(
            candidate_label=label_match.group(0) if label_match else "MASKED_CANDIDATE",
            total_experience=exp,
            current_location=location_match.group(1).strip() if location_match else "Unknown",
            skills=skills,
            certifications=certifications,
            domains=domains,
            rate_lpa=rate,
            availability_days=availability,
            summary=summary,
            evidence={
                "experience": "Parsed from years-of-experience patterns.",
                "skills": "Matched against enterprise HRIS skill taxonomy.",
                "rate": "Parsed from expected salary/rate/CTC text.",
            },
        )

    def _first_float(self, pattern: str, text: str, default: float) -> float:
        match = re.search(pattern, text, re.I)
        return float(match.group(1)) if match else default

