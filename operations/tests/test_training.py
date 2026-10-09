import tempfile
from pathlib import Path

from django.test import SimpleTestCase
from PIL import Image

from scripts.train_vision import inspect_dataset


class TrainingDatasetTests(SimpleTestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.config = self.root / "dataset.yaml"
        self.config.write_text(
            "path: .\ntrain: images/train\nval: images/val\ntest: images/test\nnames: [car, person]\n"
        )
        for split, color in zip(["train", "val", "test"], ["red", "blue", "green"], strict=True):
            (self.root / "images" / split).mkdir(parents=True)
            (self.root / "labels" / split).mkdir(parents=True)
            Image.new("RGB", (8, 8), color).save(self.root / "images" / split / "frame.png")
            (self.root / "labels" / split / "frame.txt").write_text("0 0.5 0.5 0.5 0.5\n")

    def test_valid_dataset_and_fingerprint(self):
        result = inspect_dataset(self.config)
        self.assertEqual(result["counts"]["test"]["images"], 1)
        self.assertEqual(len(result["sha256"]), 64)

    def test_missing_labels_and_invalid_boxes(self):
        label = self.root / "labels" / "test" / "frame.txt"
        for value in ["0 nan 0.5 1 1", "0 0.1 0.5 1 1", "2 0.5 0.5 0.5 0.5"]:
            label.write_text(value)
            with self.assertRaises(ValueError):
                inspect_dataset(self.config)
        label.unlink()
        with self.assertRaises(ValueError):
            inspect_dataset(self.config)

    def test_duplicates_across_splits_and_downloads_rejected(self):
        train = self.root / "images" / "train" / "frame.png"
        (self.root / "images" / "test" / "frame.png").write_bytes(train.read_bytes())
        with self.assertRaises(ValueError):
            inspect_dataset(self.config)
        self.config.write_text(self.config.read_text() + "download: echo forbidden\n")
        with self.assertRaises(ValueError):
            inspect_dataset(self.config)
