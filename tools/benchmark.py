"""Mede comparação em memória, sem rede, com registros sintéticos."""
import platform
from pathlib import Path
import statistics
import sys
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import run

print(platform.platform(), sys.version.split()[0])
for relations, observations in ((10, 10), (10, 100), (100, 500)):
    data = {"relatos": {f"R{i}": f"Ref {i}" for i in range(relations)},
            "detalhes": [{"item": f"Obs {i}", "em": ["R0", "R1"]} for i in range(observations)]}
    measurements = []
    for _ in range(5):
        start = perf_counter()
        result = run(data, incluir_estatisticas=True)
        measurements.append((perf_counter() - start) * 1000)
        assert len(result["matriz"]) == observations
    print(f"{relations} x {observations}: mediana {statistics.median(measurements):.3f} ms (5 execuções)")
