from __future__ import annotations

import re


EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_RE = re.compile(r"(?:(?:\+?\d{1,3}[\s-]?)?(?:\(?\d{3,5}\)?[\s-]?)?\d{3,5}[\s-]?\d{4,6})")
NAME_RE = re.compile(r"(?im)^\s*(?:name\s*[:\-]\s*)?([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,3})\s*$")
ADDRESS_RE = re.compile(r"(?im)^(address|location)\s*[:\-]\s*(.+)$")


class PIIMasker:
    def mask(self, text: str) -> tuple[str, dict[str, list[str]]]:
        pii: dict[str, list[str]] = {"names": [], "emails": [], "phones": [], "locations": []}
        masked = text

        for idx, value in enumerate(dict.fromkeys(EMAIL_RE.findall(text)), start=1):
            pii["emails"].append(value)
            masked = masked.replace(value, f"EMAIL_{idx}")

        phone_values = [p.strip() for p in PHONE_RE.findall(text) if len(re.sub(r"\D", "", p)) >= 10]
        for idx, value in enumerate(dict.fromkeys(phone_values), start=1):
            pii["phones"].append(value)
            masked = masked.replace(value, f"PHONE_{idx}")

        name_matches = []
        for match in NAME_RE.finditer(text):
            candidate = match.group(1).strip()
            if candidate.lower() not in {"professional summary", "technical skills", "work experience"}:
                name_matches.append(candidate)
        for idx, value in enumerate(dict.fromkeys(name_matches[:2]), start=1):
            pii["names"].append(value)
            masked = re.sub(re.escape(value), f"NAME_{idx}", masked, count=1)

        for idx, match in enumerate(ADDRESS_RE.finditer(text), start=1):
            value = match.group(2).strip()
            pii["locations"].append(value)
            masked = masked.replace(value, f"LOCATION_{idx}", 1)

        return masked, pii

