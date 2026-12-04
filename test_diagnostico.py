import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parent


class DiagnosticoCliTests(unittest.TestCase):
    def executar(self, dados, *args):
        return subprocess.run(
            [sys.executable, str(ROOT / "app.py"), "-", *args],
            input=json.dumps(dados, ensure_ascii=False).encode("utf-8"),
            capture_output=True, check=False, timeout=10,
        )

    def base(self):
        return {
            "relatos": {"Relato Á": "Referência A", "Relato B": "Referência B", "Relato C": "Referência C"},
            "detalhes": [
                {"item": "Anotação compartilhada", "em": ["relato a", "Relato B"]},
                {"item": "Anotação exclusiva", "em": ["RELATO A", "Relato Á"]},
                {"item": "Anotação de outro relato", "em": ["Relato B"]},
            ],
        }

    def test_conta_registros_do_leitor_com_nomes_normalizados(self):
        dados = self.base()
        dados["diagnostico"] = True
        resultado = self.executar(dados)
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        saida = json.loads(resultado.stdout)
        self.assertEqual(saida["estatisticas"], {
            "Relato Á": {"observados": 2, "nao_registrados": 1, "exclusivos": 1, "percentual_registrado": 66.7},
            "Relato B": {"observados": 2, "nao_registrados": 1, "exclusivos": 1, "percentual_registrado": 66.7},
            "Relato C": {"observados": 0, "nao_registrados": 3, "exclusivos": 0, "percentual_registrado": 0.0},
        })

    def test_entrada_sem_anotacoes_nao_divide_por_zero(self):
        dados = self.base()
        dados.update(detalhes=[], diagnostico=True)
        resultado = self.executar(dados)
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        saida = json.loads(resultado.stdout)["estatisticas"]
        self.assertEqual(len(saida), 3)
        for estatisticas in saida.values():
            self.assertEqual(estatisticas, {
                "observados": 0, "nao_registrados": 0, "exclusivos": 0, "percentual_registrado": 0.0,
            })

    def test_saida_padrao_e_csv_nao_mudam(self):
        dados = self.base()
        resultado_padrao = self.executar(dados)
        self.assertEqual(resultado_padrao.returncode, 0, resultado_padrao.stderr)
        self.assertNotIn("estatisticas", json.loads(resultado_padrao.stdout))
        resultado_inativo = self.executar({**dados, "diagnostico": False})
        self.assertEqual(resultado_padrao.stdout, resultado_inativo.stdout)

        csv_padrao = self.executar(dados, "--csv")
        csv_com_diagnostico = self.executar({**dados, "diagnostico": True}, "--csv")
        self.assertEqual(csv_padrao.returncode, 0, csv_padrao.stderr)
        self.assertEqual(csv_com_diagnostico.returncode, 0, csv_com_diagnostico.stderr)
        self.assertEqual(csv_padrao.stdout, csv_com_diagnostico.stdout)

    def test_csv_estatisticas_usa_o_mesmo_diagnostico_sem_exigir_flag_no_json(self):
        dados = self.base()
        dados["diagnostico"] = False
        resultado = self.executar(dados, "--csv-estatisticas")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        linhas = list(csv.reader(io.StringIO(resultado.stdout.decode("utf-8")), delimiter=";"))
        self.assertEqual(linhas, [
            ["relato", "referencia", "observados", "nao_registrados", "exclusivos", "percentual_registrado"],
            ["Relato Á", "Referência A", "2", "1", "1", "66.7"],
            ["Relato B", "Referência B", "2", "1", "1", "66.7"],
            ["Relato C", "Referência C", "0", "3", "0", "0.0"],
        ])
        dados["diagnostico"] = True
        self.assertEqual(self.executar(dados, "--csv-estatisticas").stdout, resultado.stdout)

    def test_csv_estatisticas_inclui_relato_sem_anotacoes(self):
        dados = self.base()
        dados["detalhes"] = []
        resultado = self.executar(dados, "--csv-estatisticas")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        linhas = list(csv.reader(io.StringIO(resultado.stdout.decode("utf-8")), delimiter=";"))
        self.assertEqual(len(linhas), 4)
        self.assertTrue(all(linha[2:] == ["0", "0", "0", "0.0"] for linha in linhas[1:]))

    def test_csv_estatisticas_preserva_validacao_e_nao_combina_com_csv(self):
        dados = self.base()
        dados["diagnostico"] = "sim"
        for entrada, opcoes in (
            (dados, ("--csv-estatisticas",)),
            (self.base(), ("--csv", "--csv-estatisticas")),
        ):
            with self.subTest(opcoes=opcoes):
                resultado = self.executar(entrada, *opcoes)
                self.assertEqual(resultado.returncode, 2)
                self.assertEqual(resultado.stdout, b"")

    def test_rejeita_opcao_que_nao_e_booleana(self):
        for valor in (None, 1, "true"):
            with self.subTest(valor=valor):
                dados = {**self.base(), "diagnostico": valor}
                resultado = self.executar(dados)
                self.assertEqual(resultado.returncode, 2)
                self.assertEqual(resultado.stdout, b"")
                self.assertIn(b"diagnostico", resultado.stderr)
