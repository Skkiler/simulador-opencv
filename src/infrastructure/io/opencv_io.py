"""Leitura/escrita OpenCV tolerante a caminhos Unicode no Windows.

``cv2.imread`` e ``cv2.imwrite`` usam internamente APIs C/C++ que podem falhar
em caminhos com caracteres não ASCII em alguns ambientes Windows. O projeto é
frequentemente executado em pastas como ``4ª Semestre``; por isso centralizamos
as operações em ``numpy.fromfile``/``tofile`` + ``cv2.imdecode``/``imencode``.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import cv2
import numpy as np


def imread_unicode(path: str | Path, flags: int = cv2.IMREAD_COLOR):
    """Lê imagem com OpenCV mesmo quando o caminho possui acentos/símbolos.

    Retorna ``None`` se o arquivo não existir ou não puder ser decodificado,
    mantendo o mesmo contrato prático de ``cv2.imread``.
    """
    p = Path(path)
    try:
        if not p.is_file():
            return None
        data = np.fromfile(str(p), dtype=np.uint8)
        if data.size == 0:
            return None
        return cv2.imdecode(data, flags)
    except Exception:
        return None


def imwrite_unicode(path: str | Path, image: Any, params: list[int] | None = None) -> bool:
    """Escreve imagem com OpenCV em caminhos Unicode.

    Usa a extensão do arquivo para escolher o encoder. Cria a pasta de destino
    quando necessário.
    """
    p = Path(path)
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        ext = p.suffix or ".png"
        ok, data = cv2.imencode(ext, image, params or [])
        if not ok:
            return False
        data.tofile(str(p))
        return True
    except Exception:
        return False
