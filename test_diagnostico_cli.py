import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

APP = Path(__file__).with_name("app.py")


class DiagnosticoCliTests(unittest.TestCase):
    def setUp(self):
        self.dados = {
            "relatos": {"Mateus": "Mt 1", "Lucas": "Lc 1"},
            "detalhes": [{"item": "Uma observação", "em": ["Mateus"]}],
        }

    def cli(self, *args, origem="-"):
        return subprocess.run([sys.executable, str(APP), str(origem), *args],
                              input=json.dumps(self.dados), encoding="utf-8", capture_output=True)

    def test_opcao_equivale_a_configuracao_do_json(self):
        novo = self.cli("--diagnostico")
        self.assertEqual(novo.returncode, 0, novo.stderr)
        self.dados["diagnostico"] = True
        anterior = self.cli()
        self.assertEqual(anterior.returncode, 0, anterior.stderr)
        self.assertEqual(novo.stdout, anterior.stdout)
        self.assertEqual(json.loads(novo.stdout)["estatisticas"]["Lucas"]["observados"], 0)

    def test_arquivo_com_configuracao_falsa_nao_muda(self):
        self.dados["diagnostico"] = False
        with tempfile.TemporaryDirectory() as pasta:
            caminho = Path(pasta) / "entrada.json"
            original = json.dumps(self.dados).encode("utf-8")
            caminho.write_bytes(original)
            novo = self.cli("--diagnostico", origem=caminho)
            self.assertEqual(novo.returncode, 0, novo.stderr)
            self.assertIn("estatisticas", json.loads(novo.stdout))
            self.assertEqual(caminho.read_bytes(), original)

    def test_argumentos_de_saida_sao_exclusivos(self):
        for formato in ("--csv", "--csv-estatisticas"):
            with self.subTest(formato=formato):
                resultado = self.cli(formato, "--diagnostico")
                self.assertEqual(resultado.returncode, 2)
                self.assertIn("not allowed with argument", resultado.stderr)
                self.assertEqual(resultado.stdout, "")

    def test_opcao_nao_oculta_configuracao_invalida(self):
        self.dados["diagnostico"] = "sim"
        resultado = self.cli("--diagnostico")
        self.assertEqual(resultado.returncode, 2)
        self.assertIn("diagnostico deve ser booleano", resultado.stderr)
        self.assertEqual(resultado.stdout, "")
