"""Preparacion explicita del modelo oficial. Nunca se ejecuta al iniciar Django."""

import hashlib
import json
import shutil
import tempfile
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent.parent
URL = "https://github.com/ultralytics/assets/releases/download/v8.4.0/yolo26s.pt"
SHA256 = "646f8bc3fe0a656803d95c294f7852321748cb29d13466a1af8862e2db384a1b"


def digest(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def main():
    directory = ROOT / "runtime" / "models"
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / "yolo26s.pt"
    if target.exists():
        if digest(target) != SHA256:
            raise SystemExit("El modelo existente no coincide con el oficial; se conserva sin reemplazar.")
    else:
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(dir=directory, suffix=".part", delete=False) as handle:
                temporary = Path(handle.name)
                with urlopen(URL, timeout=120) as response:
                    shutil.copyfileobj(response, handle)
            if digest(temporary) != SHA256:
                raise SystemExit("La descarga no coincide con el SHA-256 oficial.")
            temporary.replace(target)
        finally:
            if temporary:
                temporary.unlink(missing_ok=True)
    (directory / "yolo26s.manifest.json").write_text(
        json.dumps(
            {
                "model": target.name,
                "url": URL,
                "sha256": SHA256,
                "license": "AGPL-3.0; alternativa Enterprise de Ultralytics",
                "license_url": "https://www.ultralytics.com/license",
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"Modelo local verificado: {target.name}. SHA-256: {SHA256}")


if __name__ == "__main__":
    main()
