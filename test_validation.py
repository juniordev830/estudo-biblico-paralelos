import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from app import run

ROOT = Path(__file__).resolve().parent

class InputValidationTest(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "exemplo.json").read_text(encoding="utf-8"))

    def test_root_must_be_object(self):
        for value in (None, [], "texto", 3, True):
            with self.subTest(value=value), self.assertRaises(ValueError):
                run(value)

    def test_valid_input_is_not_mutated(self):
        original = copy.deepcopy(self.data)
        run(self.data)
        self.assertEqual(self.data, original)

    def test_invalid_json_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "invalid.json"
            path.write_text('{"incompleto":', encoding="utf-8")
            result = subprocess.run([sys.executable, str(ROOT / "app.py"), str(path)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertNotIn("Traceback", result.stderr)

    def test_missing_file_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run([sys.executable, str(ROOT / "app.py"), str(Path(tmp) / "missing.json")], capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertNotIn("Traceback", result.stderr)

    def test_collection_requires_objects(self):
        for value in ({}, None, "", 42, [None], ["texto"], [[]], [True]):
            with self.subTest(value=value):
                data = copy.deepcopy(self.data)
                data['detalhes'] = value
                with self.assertRaises(ValueError):
                    run(data)

    def test_invalid_collection_cli(self):
        self.data['detalhes'] = {}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "invalid.json"
            path.write_text(json.dumps(self.data), encoding="utf-8")
            result = subprocess.run([sys.executable, str(ROOT / "app.py"), str(path)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertNotIn("Traceback", result.stderr)

    def test_relations_must_be_object(self):
        for value in (None, [], "texto", 2):
            with self.subTest(value=value):
                self.data["relatos"] = value
                with self.assertRaises(ValueError):
                    run(self.data)


    def test_cli_recusa_relato_com_nome_vazio_apos_normalizacao(self):
        dados = {
            "relatos": {"Mateus": "Mateus 14", "\u0301": "Marcos 6"},
            "detalhes": [{"item": "Uma observação", "em": ["\u0300"]}],
        }
        resultado = subprocess.run(
            [sys.executable, str(ROOT / "app.py"), "-", "--csv-estatisticas"],
            input=json.dumps(dados), capture_output=True, encoding="utf-8",
        )
        self.assertEqual(resultado.returncode, 2, resultado.stderr)
        self.assertEqual(resultado.stdout, "")
        self.assertIn("nome do relato", resultado.stderr)

    def test_cli_recusa_referencia_a_relato_sem_nome_normalizado(self):
        dados = {
            "relatos": {"Mateus": "Mateus 14", "Marcos": "Marcos 6"},
            "detalhes": [{"item": "Uma observação", "em": ["\u0301"]}],
        }
        resultado = subprocess.run(
            [sys.executable, str(ROOT / "app.py"), "-"],
            input=json.dumps(dados), capture_output=True, encoding="utf-8",
        )
        self.assertEqual(resultado.returncode, 2, resultado.stderr)
        self.assertEqual(resultado.stdout, "")
        self.assertIn("nome do relato", resultado.stderr)

    def test_unicode_incompleto_nao_produz_saida_parcial(self):
        dados = {
            "relatos": {"Alfa": "Referência A", "Beta": "Referência B"},
            "detalhes": [
                {"item": "Observação válida", "em": ["Alfa"]},
                {"item": "Observação incompleta \ud800", "em": ["Beta"]},
            ],
        }
        for flags in ((), ("--diagnostico",), ("--csv",), ("--csv-estatisticas",)):
            with self.subTest(flags=flags):
                resultado = subprocess.run(
                    [sys.executable, str(ROOT / "app.py"), "-", *flags],
                    input=json.dumps(dados), capture_output=True, encoding="utf-8", timeout=10,
                )
                self.assertEqual(resultado.returncode, 2, resultado.stderr)
                self.assertEqual(resultado.stdout, "")
                self.assertNotIn("Traceback", resultado.stderr)
                self.assertIn("Unicode incompleto", resultado.stderr)

    def test_unicode_completo_e_preservado_em_json_e_csv(self):
        dados = {
            "relatos": {"Alfa": "Referência A", "Béta": "Referência B"},
            "detalhes": [{"item": "Anotação 📖", "em": ["Beta"]}],
        }
        for flags in ((), ("--csv",)):
            with self.subTest(flags=flags):
                resultado = subprocess.run(
                    [sys.executable, str(ROOT / "app.py"), "-", *flags],
                    input=json.dumps(dados), capture_output=True, encoding="utf-8", timeout=10,
                )
                self.assertEqual(resultado.returncode, 0, resultado.stderr)
                self.assertIn("Anotação 📖", resultado.stdout)
                self.assertIn("Béta", resultado.stdout)
