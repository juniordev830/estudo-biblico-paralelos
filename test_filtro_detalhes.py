import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest

APP = Path(__file__).with_name("app.py")
DADOS = {
    "relatos": {"A": "Registro A", "B": "Registro B", "C": "Registro C"},
    "detalhes": [
        {"item": "Janela", "em": ["A", "B"]},
        {"item": "Ponte", "em": ["A", "B", "C"]},
        {"item": "Escada", "em": ["B", " b "]},
        {"item": " Janela ", "em": ["b", "a"]},
    ],
}


class FiltroDetalhesCliTest(unittest.TestCase):
    def cli(self, *flags, dados=DADOS):
        return subprocess.run(
            [sys.executable, str(APP), "-", *flags],
            input=json.dumps(dados).encode("ascii"),
            capture_output=True, timeout=5,
        )

    def test_separa_todos_alguns_e_apenas_um_relato(self):
        for tipo, itens, comuns, exclusivos in [
            ("comuns", ["Ponte"], ["Ponte"], {}),
            ("parciais", ["Janela", "Janela"], [], {}),
            ("exclusivos", ["Escada"], [], {"B": ["Escada"]}),
        ]:
            with self.subTest(tipo=tipo):
                resultado = self.cli("--tipo-detalhe", tipo)
                self.assertEqual(resultado.returncode, 0, resultado.stderr)
                relatorio = json.loads(resultado.stdout)
                self.assertEqual(relatorio["relatos"], DADOS["relatos"])
                self.assertEqual([linha["item"] for linha in relatorio["matriz"]], itens)
                self.assertEqual(relatorio["comuns"], comuns)
                self.assertEqual(relatorio["exclusivos"], exclusivos)

    def test_exportacoes_respeitam_filtro_e_deduplicacao(self):
        filtros = ("--tipo-detalhe", "parciais", "--sem-duplicatas")
        for formato, esperado in [
            ("--csv", [
                ["detalhe", "relato", "referencia", "presente"],
                ["Janela", "A", "Registro A", "sim"],
                ["Janela", "B", "Registro B", "sim"],
                ["Janela", "C", "Registro C", "não"],
            ]),
            ("--csv-estatisticas", [
                ["relato", "referencia", "observados", "nao_registrados",
                 "exclusivos", "percentual_registrado"],
                ["A", "Registro A", "1", "0", "0", "100.0"],
                ["B", "Registro B", "1", "0", "0", "100.0"],
                ["C", "Registro C", "0", "1", "0", "0.0"],
            ]),
        ]:
            with self.subTest(formato=formato):
                resultado = self.cli(formato, *filtros)
                self.assertEqual(resultado.returncode, 0, resultado.stderr)
                linhas = csv.reader(io.StringIO(resultado.stdout.decode("utf-8")), delimiter=";")
                self.assertEqual(list(linhas), esperado)

    def test_ainda_valida_observacoes_que_seriam_ocultadas(self):
        dados = dict(DADOS, detalhes=[*DADOS["detalhes"], {"item": "Torre", "em": ["X"]}])
        resultado = self.cli("--tipo-detalhe", "comuns", dados=dados)
        self.assertEqual(resultado.returncode, 2)
        self.assertEqual(resultado.stdout, b"")
        self.assertIn(b"relatos registrados", resultado.stderr)

    def test_quando_nao_ha_parciais_a_planilha_conserva_o_cabecalho(self):
        dados = dict(DADOS, relatos={"A": "Registro A", "B": "Registro B"},
                     detalhes=[{"item": "Janela", "em": ["A", "B"]}])
        resultado = self.cli("--csv", "--tipo-detalhe", "parciais", dados=dados)
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertEqual(len(resultado.stdout.splitlines()), 1)
        self.assertIn(b'"detalhe";"relato";"referencia";"presente"', resultado.stdout)
