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

    def test_busca_combina_com_presenca_e_preserva_texto_original(self):
        dados = dict(DADOS, detalhes=[
            {"item": "Ação   no pátio", "em": ["A", "B"]},
            {"item": "Ação no pátio", "em": ["C"]},
            {"item": "Ponte", "em": ["A", "B"]},
        ])
        resultado = self.cli("--busca-detalhe", "ACAO no PA\u0301TIO",
                             "--tipo-detalhe", "parciais", "--diagnostico", dados=dados)
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        relatorio = json.loads(resultado.stdout)
        self.assertEqual([linha["item"] for linha in relatorio["matriz"]], ["Ação   no pátio"])
        self.assertEqual(relatorio["estatisticas"]["A"]["observados"], 1)
        self.assertEqual(relatorio["estatisticas"]["C"]["nao_registrados"], 1)
        resultado = self.cli("--busca-detalhe", "inexistente", "--csv", dados=dados)
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertEqual(resultado.stdout.splitlines(),
                         [b'"detalhe";"relato";"referencia";"presente"'])

    def test_busca_rejeita_termo_vazio_e_nao_oculta_erro_nos_dados(self):
        resultado = self.cli("--busca-detalhe", "\u0301 ")
        self.assertEqual(resultado.returncode, 2)
        self.assertEqual(resultado.stdout, b"")
        self.assertIn(b"busca", resultado.stderr)
        dados = dict(DADOS, detalhes=[*DADOS["detalhes"], {"item": "Torre", "em": ["X"]}])
        resultado = self.cli("--busca-detalhe", "Janela", dados=dados)
        self.assertEqual(resultado.returncode, 2)
        self.assertEqual(resultado.stdout, b"")
        self.assertIn(b"relatos registrados", resultado.stderr)

    def test_filtra_observacoes_presentes_em_todos_os_relatos_pedidos(self):
        result = self.cli("--em-relato", " a ", "--em-relato", "b", "--em-relato", "A",
                          "--tipo-detalhe", "parciais", "--sem-duplicatas", "--diagnostico")
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["relatos"], DADOS["relatos"])
        self.assertEqual(report["matriz"], [
            {"item": "Janela", "presenca": {"A": True, "B": True, "C": False}},
        ])
        self.assertEqual(report["estatisticas"]["C"]["nao_registrados"], 1)

    def test_erro_de_relato_e_catalogo_invalido_nao_geram_csv_parcial(self):
        for nome, dados, mensagem in [
            ("X", DADOS, b"relato cadastrado"),
            ("", DADOS, b"texto"),
            ("C", dict(DADOS, detalhes=[*DADOS["detalhes"], {"item": "Erro", "em": ["X"]}]),
             b"relatos registrados"),
        ]:
            with self.subTest(nome=nome, mensagem=mensagem):
                result = self.cli("--em-relato", nome, "--csv", dados=dados)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, b"")
                self.assertIn(mensagem, result.stderr)

    def test_totais_contam_presenca_sem_divulgar_textos(self):
        resultado = self.cli("--totais", "--sem-duplicatas")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertEqual(json.loads(resultado.stdout), {
            "relatos": 3, "observacoes": 3, "comuns": 1,
            "parciais": 1, "exclusivas": 1,
        })

    def test_totais_respeitam_busca_sem_resultado(self):
        resultado = self.cli("--totais", "--busca-detalhe", "inexistente")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertEqual(json.loads(resultado.stdout), {
            "relatos": 3, "observacoes": 0, "comuns": 0,
            "parciais": 0, "exclusivas": 0,
        })

    def test_totais_nao_emitem_relatorio_com_entrada_invalida(self):
        dados = dict(DADOS, detalhes=[*DADOS["detalhes"], {"item": "Outro", "em": ["X"]}])
        resultado = self.cli("--totais", "--tipo-detalhe", "comuns", dados=dados)
        self.assertEqual((resultado.returncode, resultado.stdout), (2, b""))
        self.assertIn(b"relatos registrados", resultado.stderr)

    def test_totais_nao_combinam_com_outros_formatos(self):
        for outra in ("--diagnostico", "--csv", "--csv-estatisticas"):
            with self.subTest(outra=outra):
                resultado = self.cli("--totais", outra)
                self.assertEqual((resultado.returncode, resultado.stdout), (2, b""))
                self.assertIn(b"not allowed with argument", resultado.stderr)
