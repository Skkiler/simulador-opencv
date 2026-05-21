"""Geração de base sintética mínima para demonstração.

Esta base não substitui o MVTec AD. Ela existe para permitir que o projeto rode
em seminário mesmo antes de baixar o dataset real.
"""
from __future__ import annotations

from pathlib import Path
from typing import Tuple

import numpy as np

try:
    import cv2
except Exception:  # pragma: no cover
    cv2 = None


def _desenhar_porca_base(tamanho: int = 256, angulo: float = 0.0) -> np.ndarray:
    """Cria uma porca/arruela sintética em escala de cinza."""
    img = np.zeros((tamanho, tamanho, 3), dtype=np.uint8)
    img[:] = (22, 25, 28)
    centro = (tamanho // 2, tamanho // 2)
    raio_ext = int(tamanho * 0.34)
    raio_int = int(tamanho * 0.14)
    # Polígono externo hexagonal para lembrar uma porca industrial.
    pontos = []
    for i in range(6):
        theta = np.deg2rad(60 * i + 30 + angulo)
        pontos.append((int(centro[0] + raio_ext * np.cos(theta)), int(centro[1] + raio_ext * np.sin(theta))))
    pts = np.array(pontos, dtype=np.int32)
    cv2.fillPoly(img, [pts], (178, 178, 170))
    cv2.circle(img, centro, raio_int, (22, 25, 28), -1)
    cv2.circle(img, centro, raio_int + 2, (120, 120, 116), 2)
    return img


def _aplicar_defeito(img: np.ndarray, tipo: str, rng: np.random.Generator) -> np.ndarray:
    """Aplica defeitos visuais simples: risco, mancha ou deformação."""
    out = img.copy()
    h, w = out.shape[:2]
    if tipo == "risco":
        x1, y1 = rng.integers(55, 100), rng.integers(55, 150)
        x2, y2 = rng.integers(145, 210), rng.integers(100, 200)
        cv2.line(out, (int(x1), int(y1)), (int(x2), int(y2)), (245, 245, 245), 4)
    elif tipo == "mancha":
        cx, cy = rng.integers(70, 190), rng.integers(70, 190)
        cv2.circle(out, (int(cx), int(cy)), int(rng.integers(10, 22)), (65, 65, 62), -1)
    elif tipo == "deformacao":
        pts = np.array([[w//2+55, h//2-20], [w//2+90, h//2], [w//2+55, h//2+22]], np.int32)
        cv2.fillPoly(out, [pts], (22, 25, 28))
    else:
        cv2.putText(out, "?", (100, 150), cv2.FONT_HERSHEY_SIMPLEX, 2, (230, 230, 230), 4)
    return out


def gerar_base_demo(destino: Path, total_boas: int = 20, total_defeitos: int = 18, semente: int = 42) -> Path:
    """Gera estrutura parecida com MVTec: train/good e test/<defeito>."""
    if cv2 is None:
        raise RuntimeError("OpenCV não está instalado. Instale com: pip install opencv-python")

    rng = np.random.default_rng(semente)
    base = destino / "metal_nut"
    pastas = [base / "train" / "good", base / "test" / "good", base / "test" / "risco", base / "test" / "mancha", base / "test" / "deformacao"]
    for pasta in pastas:
        pasta.mkdir(parents=True, exist_ok=True)

    for i in range(total_boas):
        img = _desenhar_porca_base(angulo=float(rng.uniform(-18, 18)))
        ruido = rng.normal(0, 3, img.shape).astype(np.int16)
        img = np.clip(img.astype(np.int16) + ruido, 0, 255).astype(np.uint8)
        pasta = base / ("train/good" if i < int(total_boas * 0.65) else "test/good")
        cv2.imwrite(str(pasta / f"good_{i:03d}.png"), img)

    tipos = ["risco", "mancha", "deformacao"]
    for i in range(total_defeitos):
        tipo = tipos[i % len(tipos)]
        img = _desenhar_porca_base(angulo=float(rng.uniform(-18, 18)))
        img = _aplicar_defeito(img, tipo, rng)
        cv2.imwrite(str(base / "test" / tipo / f"{tipo}_{i:03d}.png"), img)

    return base
