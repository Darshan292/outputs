from __future__ import annotations

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[3]
DATA_DIR = PROJECT_ROOT / "data"
RESUME_DIR = DATA_DIR / "resumes"
RUNTIME_DIR = DATA_DIR / "runtime"
FRONTEND_DIR = PROJECT_ROOT / "frontend"

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8088

