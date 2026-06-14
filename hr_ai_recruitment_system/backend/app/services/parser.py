from __future__ import annotations

from pathlib import Path


class ResumeParser:
    def parse_file(self, path: Path) -> str:
        suffix = path.suffix.lower()
        if suffix in {".txt", ".md", ".rtf"}:
            return path.read_text(encoding="utf-8", errors="ignore")
        if suffix == ".pdf":
            return self._parse_pdf(path)
        if suffix == ".docx":
            return self._parse_docx(path)
        raise ValueError(f"Unsupported resume format: {path.suffix}")

    def _parse_pdf(self, path: Path) -> str:
        import pdfplumber

        parts: list[str] = []
        with pdfplumber.open(str(path)) as pdf:
            for page in pdf.pages:
                parts.append(page.extract_text() or "")
        return "\n".join(parts)

    def _parse_docx(self, path: Path) -> str:
        import docx

        document = docx.Document(str(path))
        return "\n".join(p.text for p in document.paragraphs)

