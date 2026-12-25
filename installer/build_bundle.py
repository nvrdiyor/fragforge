"""Stage only application files. Keep frontend/dist at its runtime path."""
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUNDLE_DIR = ROOT / "installer" / "bundle"


def build_bundle():
    if not (ROOT / "frontend/dist/index.html").is_file():
        raise SystemExit("Run npm run build in frontend first.")
    if BUNDLE_DIR.exists():
        shutil.rmtree(BUNDLE_DIR)
    for folder in ("backend", "assets", "frontend/dist"):
        shutil.copytree(ROOT / folder, BUNDLE_DIR / folder, ignore=shutil.ignore_patterns(
            "tests", "__pycache__", "*.pyc", ".venv", ".env*", "google_client.json",
            "client_secret*.json", "*.enc", "api_token", "*.log"))
    for name in ("VERSION", "LICENSE", "NOTICE.md", "CHANGELOG.md"):
        shutil.copy2(ROOT / name, BUNDLE_DIR / name)


if __name__ == "__main__":
    build_bundle()
