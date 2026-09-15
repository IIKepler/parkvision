"""Verifica candidatos de Git contra secretos locales sin mostrarlos."""

import subprocess
from pathlib import Path

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parent.parent


def main():
    output = subprocess.check_output(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"], cwd=ROOT
    )
    files = sorted(set(name for name in output.decode("utf-8").split("\0") if name))
    config = dotenv_values(ROOT / ".env")
    secrets = [value for key, value in config.items() if value and ("PASSWORD" in key or "SECRET" in key)]
    prohibited = {
        ".mp4",
        ".avi",
        ".mkv",
        ".mov",
        ".jpg",
        ".jpeg",
        ".png",
        ".webp",
        ".pt",
        ".onnx",
        ".dump",
        ".backup",
        ".sqlite3",
        ".key",
        ".pem",
        ".log",
    }
    failures = []
    for name in files:
        target = ROOT / name
        if (
            name.startswith(("runtime/", ".venv/", "models/", "videos/", "backups/"))
            or target.suffix.lower() in prohibited
            or (name.startswith(".env") and name != ".env.example")
        ):
            failures.append(name)
            continue
        content = target.read_text(encoding="utf-8", errors="replace")
        if any(value in content for value in secrets):
            failures.append(name)
    if failures:
        raise SystemExit("Revisar candidatos (no se muestran secretos): " + ", ".join(failures))
    print(
        f"{len(files)} archivos candidatos: sin secretos de .env ni formatos de evidencia/base/modelos. Complementar con revisión manual."
    )


if __name__ == "__main__":
    main()
