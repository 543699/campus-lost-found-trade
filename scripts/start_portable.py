"""Start the Windows x64 portable demo with a bundled Python runtime."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import secrets
import sys
import threading
import urllib.request
import webbrowser


ROOT = Path(__file__).resolve().parents[1]


def open_when_ready(url: str) -> None:
    for _ in range(180):
        try:
            with urllib.request.urlopen(url + "health", timeout=1) as response:
                if response.status == 200:
                    webbrowser.open(url + "#/board")
                    return
        except OSError:
            threading.Event().wait(1)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=5188)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    os.chdir(ROOT)
    sys.path.insert(0, str(ROOT))
    os.environ.setdefault("YOLO_CONFIG_DIR", str(ROOT / ".local" / "ultralytics"))
    os.environ.setdefault("YOLO_AUTOINSTALL", "false")
    os.environ.setdefault("OMP_NUM_THREADS", "4")
    os.environ.setdefault("MKL_NUM_THREADS", "4")

    env = ROOT / ".env"
    if not env.exists():
        config = {
            "DATABASE_URL": "sqlite:///./dev.db",
            "JWT_SECRET": secrets.token_urlsafe(48),
            "DEBUG": "true",
            "YOLO_COCO_MODEL": "smartfind.pt",
            "YOLO_WORLD_MODEL": "yolov8s-world.pt",
            "YOLO_DEVICE": "cpu",
            "YOLO_CONF_THRESHOLD": "0.40",
            "SMARTFIND_WORLD_ENABLED": "true",
            "CIRCULATION_WORKER_ENABLED": "false",
            "MAINTENANCE_ENABLED": "false",
            "HANDOVER_TTL_SEC": "60",
        }
        env.write_text("".join(f"{key}={value}\n" for key, value in config.items()), encoding="utf-8")

    from alembic import command
    from alembic.config import Config

    command.upgrade(Config(str(ROOT / "migrations" / "alembic.ini")), "head")

    from scripts.seed_trade_demo import main as seed_accounts
    from scripts.seed_trade_showcase import main as seed_examples

    seed_accounts()
    seed_examples()

    import uvicorn
    from fastapi.staticfiles import StaticFiles

    from app.main import app
    from app.services import match_service

    # Keep optional corpus downloads out of the portable demo.
    match_service.USE_WORDNET = False

    app.mount("/", StaticFiles(directory=ROOT / "web" / "dist", html=True), name="frontend")
    url = f"http://127.0.0.1:{args.port}/"
    print(f"Campus Lost & Found: {url}#/board", flush=True)
    if not args.no_browser:
        threading.Thread(target=open_when_ready, args=(url,), daemon=True).start()
    uvicorn.run(app, host="127.0.0.1", port=args.port, workers=1, loop="asyncio", http="h11")


if __name__ == "__main__":
    main()
