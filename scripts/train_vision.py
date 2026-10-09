"""Explicit local training/validation. Never imports Django or changes deployed weights."""

import argparse
import hashlib
import json
import math
import os
import shutil
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

ROOT = Path(__file__).resolve().parent.parent
CLASSES = {"car", "motorcycle", "bus", "truck", "person"}


def digest(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def inspect_dataset(config):
    import yaml
    from PIL import Image

    if str(config).startswith(("\\\\", "//")) or "://" in str(config):
        raise ValueError("El dataset debe estar en un disco local.")
    config = Path(config).resolve(strict=True)
    data = yaml.safe_load(config.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or set(data) - {"path", "train", "val", "test", "names", "nc"}:
        raise ValueError("Solo se permiten path, train, val, test, names y nc; no descargas ni scripts.")
    names = data.get("names")
    if isinstance(names, dict) and set(names) == set(range(len(names))):
        names = [names[index] for index in range(len(names))]
    if not isinstance(names, list) or not names or not all(isinstance(name, str) for name in names):
        raise ValueError("names debe contener clases consecutivas desde 0.")
    if len(set(names)) != len(names) or not set(names) <= CLASSES:
        raise ValueError("Clases permitidas sin duplicados: car, motorcycle, bus, truck, person.")
    directory = data.get("path", ".")
    if not isinstance(directory, str) or directory.startswith(("\\\\", "//")) or "://" in directory:
        raise ValueError("path debe ser una carpeta local.")
    if "nc" in data and data["nc"] != len(names):
        raise ValueError("nc no coincide con names.")
    root = (config.parent / directory).resolve(strict=True)
    counts, hashes, fingerprint = {}, {}, hashlib.sha256()
    fingerprint.update(json.dumps(names).encode())
    for split in ("train", "val", "test"):
        if data.get(split) != f"images/{split}":
            raise ValueError(f"{split} debe ser images/{split}, con etiquetas en labels/{split}.")
        images = sorted((root / "images" / split).glob("*"))
        images = [p for p in images if p.suffix.lower() in {".jpg", ".jpeg", ".png"}]
        if not images:
            raise ValueError(f"Sin imagenes en {split}.")
        stems = set()
        positives = 0
        for image in images:
            if image.stem in stems:
                raise ValueError(f"Nombre de imagen duplicado: {image.stem}")
            stems.add(image.stem)
            with Image.open(image) as opened:
                opened.verify()
            image_hash = digest(image)
            if image_hash in hashes and hashes[image_hash] != split:
                raise ValueError("Una misma imagen aparece en distintas particiones.")
            hashes[image_hash] = split
            label = root / "labels" / split / f"{image.stem}.txt"
            if not label.is_file():
                raise ValueError(f"Falta etiqueta {label.name}; negativos requieren archivo vacio explicito.")
            lines = label.read_text(encoding="utf-8").splitlines()
            for line in lines:
                values = line.split()
                if len(values) != 5 or not values[0].isdigit() or int(values[0]) >= len(names):
                    raise ValueError(f"Etiqueta YOLO invalida: {label.name}")
                x, y, w, h = map(float, values[1:])
                if not all(math.isfinite(v) for v in (x, y, w, h)) or not (0 < w <= 1 and 0 < h <= 1):
                    raise ValueError(f"Dimensiones invalidas: {label.name}")
                if min(x - w / 2, y - h / 2) < -0.00001 or max(x + w / 2, y + h / 2) > 1.00001:
                    raise ValueError(f"Caja fuera de la imagen: {label.name}")
            positives += bool(lines)
            fingerprint.update(f"{split}/{image.name}:{image_hash}:{digest(label)}".encode())
        if not positives:
            raise ValueError(f"{split} necesita al menos una imagen con objetos anotados.")
        counts[split] = {"images": len(images), "positive_images": positives}
    return {"path": str(root), "names": names, "counts": counts, "sha256": fingerprint.hexdigest()}


def positive(value):
    value = int(value)
    if value < 1:
        raise argparse.ArgumentTypeError("Debe ser mayor que cero.")
    return value


def no_network(*args, **kwargs):
    raise OSError("El entrenamiento local no permite conexiones de red.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["check", "train", "validate"])
    parser.add_argument("--data", required=True, type=Path)
    parser.add_argument("--weights", type=Path)
    parser.add_argument("--epochs", type=positive, default=50)
    parser.add_argument("--batch", type=positive, default=2)
    parser.add_argument("--imgsz", type=int, choices=[640, 960, 1280], default=640)
    parser.add_argument("--device", choices=["cpu", "0"], default="cpu")
    args = parser.parse_args()
    try:
        dataset = inspect_dataset(args.data)
        if args.action == "check":
            print(json.dumps(dataset, indent=2))
            return
        if args.weights and (str(args.weights).startswith(("\\\\", "//")) or "://" in str(args.weights)):
            raise ValueError("Los pesos deben estar en un disco local.")
        if not args.weights or not args.weights.is_file() or args.weights.suffix != ".pt":
            raise ValueError("Indica --weights con un archivo .pt local confiable ya existente.")
        config = ROOT / "runtime" / "training-config"
        config.mkdir(parents=True, exist_ok=True)
        os.environ.update(YOLO_OFFLINE="true", YOLO_AUTOINSTALL="false", YOLO_CONFIG_DIR=str(config))
        font = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / "arial.ttf"
        if font.is_file() and not (config / "Arial.ttf").exists():
            shutil.copyfile(font, config / "Arial.ttf")
        # Isolated process: fail closed on network attempts from optional integrations.
        with patch("socket.socket.connect", no_network), patch("socket.socket.connect_ex", no_network):
            import ultralytics
            import yaml
            from ultralytics import YOLO

            integrations = ["sync", "hub", "wandb", "mlflow", "comet", "clearml", "neptune", "dvc", "raytune"]
            ultralytics.settings.update({key: False for key in integrations if key in ultralytics.settings})
            model = YOLO(str(args.weights.resolve()), task="detect")
            if args.action == "validate" and list(model.names.values()) != dataset["names"]:
                raise ValueError(
                    "Las clases/IDs del modelo y del dataset no coinciden. No se pueden comparar metricas."
                )
            run = ROOT / "runtime" / "training" / f"{args.action}-{uuid4().hex[:12]}"
            run.mkdir(parents=True)
            normalized = run / "dataset.yaml"
            normalized.write_text(
                yaml.safe_dump(
                    {
                        "path": dataset["path"],
                        "names": dataset["names"],
                        **{split: f"images/{split}" for split in ("train", "val", "test")},
                    }
                ),
                encoding="utf-8",
            )
            options = dict(
                data=str(normalized),
                imgsz=args.imgsz,
                batch=args.batch,
                device=args.device,
                workers=0,
                project=str(run),
                name="results",
                plots=False,
            )
            manifest = {
                "dataset": dataset,
                "weights_sha256": digest(args.weights),
                "action": args.action,
                "engine": ultralytics.__version__,
                "options": options,
                "epochs": args.epochs,
            }
            (run / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
            if args.action == "train":
                metrics = model.train(**options, epochs=args.epochs, amp=False, seed=42, deterministic=True)
            else:
                metrics = model.val(**options, split="test")
            (run / "metrics.json").write_text(json.dumps(metrics.results_dict, indent=2), encoding="utf-8")
            print(f"Resultados locales: {run}. Modelo operativo sin cambios.")
    except (ValueError, OSError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
