from __future__ import annotations

from backend.app.core.config import DEFAULT_HOST, DEFAULT_PORT
from backend.app.web.server import create_server


def main() -> None:
    server = create_server(DEFAULT_HOST, DEFAULT_PORT)
    print(f"TalentOS AI running at http://{DEFAULT_HOST}:{DEFAULT_PORT}")
    server.serve_forever()


if __name__ == "__main__":
    main()

