"""Entradas sintéticas: privacidade e limites de amplificação."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from app import run

ROOT = Path(__file__).resolve().parent


def cli(raw, *flags, entrada="-"):
    return subprocess.run(
        [sys.executable, str(ROOT / "app.py"), entrada, *flags],
        input=raw, capture_output=True, timeout=3,
    )


class SecurityTests(unittest.TestCase):
    def test_private_duplicate_key_and_path(self):
        secret = "MARCADOR_PRIVADO"
        with tempfile.TemporaryDirectory() as directory:
            missing = Path(directory) / secret
            for result in (cli(('{"%s":1,"%s":2}' % (secret, secret)).encode()),
                           cli(b"", entrada=str(missing))):
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, b"")
                self.assertNotIn(secret.encode(), result.stderr)

    @unittest.skipUnless(hasattr(os, "mkfifo"), "FIFO disponível no POSIX")
    def test_special_inputs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            fifo = root / "fifo"
            os.mkfifo(fifo)
            link = root / "link.json"
            link.symlink_to(ROOT / "exemplo.json")
            for path in (fifo, root, link):
                with self.subTest(path=path.name):
                    result = cli(b"", entrada=str(path))
                    self.assertEqual(result.returncode, 2)
                    self.assertEqual(result.stdout, b"")

    def test_matrix_limit_and_all_outputs(self):
        data = {"relatos": {f"R{i}": f"Ref {i}" for i in range(100)},
                "detalhes": [{"item": f"Obs {i}", "em": ["R0"]} for i in range(500)]}
        self.assertEqual(len(run(data)["matriz"]), 500)
        data["detalhes"].append({"item": "Obs extra", "em": ["R0"]})
        for flags in ((), ("--csv",), ("--totais",)):
            result = cli(json.dumps(data).encode(), *flags)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, b"")
            self.assertIn(b"50.000", result.stderr)

    def test_large_repeated_references(self):
        data = {"relatos": {"A": "r" * 100_000, "B": "s"},
                "detalhes": [{"item": "Obs", "em": ["A"]}] * 100}
        result = cli(json.dumps(data).encode(), "--csv")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, b"")
        self.assertIn(b"volume", result.stderr)

    def test_invalid_controls(self):
        for value in ("texto\x00", "texto\x1b", "texto\x85"):
            data = {"relatos": {"A": "Ref A", "B": "Ref B"},
                    "detalhes": [{"item": value, "em": ["A"]}]}
            result = cli(json.dumps(data).encode(), "--csv")
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, b"")
