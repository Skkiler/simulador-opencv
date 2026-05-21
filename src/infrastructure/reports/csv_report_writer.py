"""Exportação CSV dos resultados."""
from __future__ import annotations

import csv
from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Any, Iterable

from src.interfaces.reporters import EscritorRelatorio


class CSVReportWriter(EscritorRelatorio):
    """Salva linhas dataclass em CSV."""

    def salvar(self, linhas: Iterable[Any], destino: Path) -> Path:
        linhas = list(linhas)
        destino.parent.mkdir(parents=True, exist_ok=True)
        if not linhas:
            destino.write_text("", encoding="utf-8")
            return destino
        registros = [asdict(l) if is_dataclass(l) else dict(l) for l in linhas]
        with destino.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(registros[0].keys()))
            writer.writeheader()
            writer.writerows(registros)
        return destino
