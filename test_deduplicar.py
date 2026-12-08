import csv
import io
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

APP = Path(__file__).with_name("app.py")
DADOS = {
    "relatos": {"Árvore": "Registro A", "Ponte": "Registro B"},
    "detalhes": [
        {"item": "Janela", "em": ["Árvore", "Ponte"]},
        {"item": "Escada", "em": ["Árvore"]},
        {"item": " Janela ", "em": [" ponte ", "ARVORE", "Ponte"]},
        {"item": "Janela", "em": ["Ponte"]},
        {"item": "janela", "em": ["Árvore"]},
    ],
}


class DeduplicarCliTest(unittest.TestCase):
    def cli(self, *flags, dados=DADOS):
        return subprocess.run(
            [sys.executable, str(APP), "-", *flags], input=json.dumps(dados).encode("ascii"),
            capture_output=True, timeout=5,
        )

    def test_diagnostico_reflete_as_linhas_exibidas(self):
        normal = json.loads(self.cli("--diagnostico").stdout)
        self.assertEqual(len(normal["matriz"]), 5)
        result = self.cli("--diagnostico", "--sem-duplicatas")
        self.assertEqual(result.returncode, 0, result.stderr)
        relatorio = json.loads(result.stdout)
        self.assertEqual([linha["item"] for linha in relatorio["matriz"]],
                         ["Janela", "Escada", "Janela", "janela"])
        self.assertEqual(relatorio["comuns"], ["Janela"])
        self.assertEqual(relatorio["exclusivos"], {"Árvore": ["Escada", "janela"], "Ponte": ["Janela"]})
        self.assertEqual(relatorio["estatisticas"]["Árvore"], dict(
            observados=3, nao_registrados=1, exclusivos=2, percentual_registrado=75.0,
        ))
        self.assertEqual(relatorio["estatisticas"]["Ponte"], dict(
            observados=2, nao_registrados=2, exclusivos=1, percentual_registrado=50.0,
        ))

    def test_csv_de_presenca_e_estatisticas(self):
        def linhas(*flags):
            result = self.cli(*flags)
            self.assertEqual(result.returncode, 0, result.stderr)
            return list(csv.DictReader(io.StringIO(result.stdout.decode("utf-8")), delimiter=";"))

        self.assertEqual(len(linhas("--csv")), 10)
        matriz = linhas("--csv", "--sem-duplicatas")
        self.assertEqual(len(matriz), 8)
        self.assertEqual([l["detalhe"] for l in matriz[::2]], ["Janela", "Escada", "Janela", "janela"])
        self.assertEqual([l["presente"] for l in matriz[4:6]], ["não", "sim"])
        estatisticas = linhas("--csv-estatisticas", "--sem-duplicatas")
        self.assertEqual([(l["relato"], l["percentual_registrado"]) for l in estatisticas],
                         [("Árvore", "75.0"), ("Ponte", "50.0")])

    def test_respeita_validacao_e_nao_reescreve_arquivo(self):
        dados = dict(DADOS, detalhes=[*DADOS["detalhes"], {"item": "Janela", "em": ["Outro"]}])
        result = self.cli("--sem-duplicatas", dados=dados)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, b"")
        self.assertIn(b"relatos registrados", result.stderr)

        with TemporaryDirectory() as pasta:
            caminho = Path(pasta) / "entrada.json"
            original = json.dumps(DADOS).encode("ascii")
            caminho.write_bytes(original)
            result = subprocess.run([sys.executable, str(APP), str(caminho), "--sem-duplicatas"],
                                    capture_output=True, timeout=5)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(caminho.read_bytes(), original)
