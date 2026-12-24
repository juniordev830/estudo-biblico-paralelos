"""Empacota apenas código, documentação e exemplos versionados."""
from pathlib import Path
import sys
from zipfile import ZIP_STORED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
FILES = (
    "LICENSE", "README.md", "CHANGELOG.md", "app.py", "relatorio_csv.py", "exemplo.json",
    "docs/ENGENHARIA_REVERSA.md", "docs/specs/deduplicar-detalhes.md",
    "docs/specs/diagnostico-na-cli.md", "docs/specs/texto-utf8-completo.md",
    "test_app.py", "test_deduplicar.py", "test_diagnostico.py", "test_diagnostico_cli.py",
    "test_filtro_detalhes.py", "test_json_size_limit.py", "test_relation_names.py",
    "test_saida_csv.py", "test_stdin.py", "test_validation.py", "test_seguranca.py",
    "tools/pacote.py", "tools/verificar_pacote.py", "tools/benchmark.py",
)


def build(destination):
    with ZipFile(destination, "x", compression=ZIP_STORED) as archive:
        for name in sorted(FILES):
            info = ZipInfo("estudo-biblico-paralelos-1.0.0/" + name, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, (ROOT / name).read_bytes())


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Uso: python tools/pacote.py NOVO_ARQUIVO.zip")
    build(sys.argv[1])
