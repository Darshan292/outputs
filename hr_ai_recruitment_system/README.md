# TalentOS AI Recruitment System

Enterprise-style HR/recruitment system for client requisition intake, job description generation, resume ingestion, PII masking, LLM-style fact extraction, hybrid candidate ranking, interview workflow tracking, scorecards, comments, and audit-friendly AI explanations.

This is intentionally a full project, not a single-file demo.

## What Is AI Here?

The system has two AI layers:

1. **LLM extraction layer**
   - `backend/app/ai/llm.py`
   - Uses an OpenAI-compatible API when `OPENAI_API_KEY` is set.
   - Falls back to a deterministic local extractor for offline testing.
   - Receives masked resume text, never raw PII.

2. **Hybrid ranking layer**
   - `backend/app/ai/ranker.py`
   - Uses TF-IDF style vector similarity implemented with NumPy.
   - Combines semantic similarity with structured rules: required skills, minimum experience, budget cap, domain, certifications, availability, and risk controls.
   - Produces explainable scoring instead of only nearest-neighbor retrieval.

This is more accurate for enterprise hiring than pure vector search because vector similarity alone can rank a fluent but over-budget or uncertified candidate above a compliant candidate.

## Project Structure

```text
hr_ai_recruitment_system/
  backend/
    app/
      ai/
      core/
      data/
      services/
      web/
    main.py
  frontend/
    index.html
    assets/
  scripts/
    run_server.py
    smoke_demo.py
  tests/
  data/
    resumes/
    runtime/
```

## Run

From this folder:

```bash
python scripts/run_server.py
```

Then open:

```text
http://localhost:8088
```

## Test

```bash
python -m unittest discover -s tests
```

## Optional Real LLM

Set:

```bash
set OPENAI_API_KEY=your_key
set OPENAI_MODEL=gpt-4.1-mini
```

Then the extraction service will call the configured model. Without a key, the local extractor is used so the project remains runnable offline.

## Included Dummy Resumes

The `data/resumes` directory contains realistic dummy resumes in text format. The parser layer supports `.txt`, `.pdf`, and `.docx`; PDF/DOCX parsing will work when those files are added.

