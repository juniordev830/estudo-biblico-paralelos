"""Verifica embalagem, extração e CLI real sem depender do checkout."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from pacote import build, FILES


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


with TemporaryDirectory() as tmp:
    directory = Path(tmp)
    first, second = directory / "a.zip", directory / "b.zip"
    build(first)
    build(second)
    assert digest(first) == digest(second)
    with ZipFile(first) as archive:
        assert archive.testzip() is None
        assert sorted(archive.namelist()) == ["estudo-biblico-paralelos-1.0.0/" + f for f in sorted(FILES)]
        archive.extractall(directory)
    root = directory / "estudo-biblico-paralelos-1.0.0"
    before = digest(root / "exemplo.json")
    def cli(*args):
        return subprocess.check_output([sys.executable, "app.py", "exemplo.json", *args], cwd=root)
    assert json.loads(cli("--totais")) == {
        "relatos": 3, "observacoes": 2, "comuns": 1, "parciais": 0, "exclusivas": 1,
    }
    assert len(json.loads(cli("--diagnostico"))["estatisticas"]) == 3
    assert len(json.loads(cli("--tipo-detalhe", "exclusivos"))["matriz"]) == 1
    assert len(cli("--csv").splitlines()) == 7
    assert len(cli("--csv-estatisticas").splitlines()) == 4
    assert digest(root / "exemplo.json") == before
    subprocess.run([sys.executable, "-m", "unittest", "discover", "-q"], cwd=root, check=True)
    print(f"ZIP reproduzível: {first.stat().st_size} bytes; SHA256 {digest(first)}")
    print("CLI extraída e arquivo de entrada íntegro.")
