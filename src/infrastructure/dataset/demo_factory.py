"""Geração de base sintética mínima para demonstração.

Esta base não substitui o MVTec AD. Ela existe para permitir que o projeto rode
em seminário mesmo antes de baixar o dataset real.
"""
from __future__ import annotations

from pathlib import Path
from typing import Tuple
import shutil

import numpy as np

try:
    import cv2
except Exception:  # pragma: no cover
    cv2 = None


from src.infrastructure.io.opencv_io import imwrite_unicode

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
    """Aplica defeitos visuais simples restritos ao material da peça."""
    out = img.copy()
    h, w = out.shape[:2]
    gray = cv2.cvtColor(out, cv2.COLOR_BGR2GRAY)
    _, mask = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    if np.mean(mask > 0) > 0.55:
        mask = cv2.bitwise_not(mask)
    # Exclui o furo central aproximado para não desenhar defeito no vazio.
    cv2.circle(mask, (w // 2, h // 2), int(min(h, w) * 0.16), 0, -1)
    ys, xs = np.where(mask > 0)
    if ys.size == 0:
        return out

    def ponto_material() -> Tuple[int, int]:
        i = int(rng.integers(0, ys.size))
        return int(xs[i]), int(ys[i])

    if tipo == "risco":
        x1, y1 = ponto_material()
        x2, y2 = ponto_material()
        scratch = np.zeros((h, w), dtype=np.uint8)
        cv2.line(scratch, (x1, y1), (x2, y2), 255, 2, cv2.LINE_AA)
        scratch = cv2.bitwise_and(scratch, mask)
        rim = cv2.subtract(cv2.dilate(scratch, np.ones((3, 3), np.uint8), iterations=1), scratch)
        out = np.clip(out.astype(np.float32) - scratch[:, :, None] / 255.0 * 24.0 + rim[:, :, None] / 255.0 * 7.0, 0, 255).astype(np.uint8)
    elif tipo == "mancha":
        cx, cy = ponto_material()
        stain = np.zeros((h, w), dtype=np.uint8)
        cv2.circle(stain, (cx, cy), int(rng.integers(8, 20)), 255, -1, cv2.LINE_AA)
        stain = cv2.GaussianBlur(cv2.bitwise_and(stain, mask), (9, 9), 0)
        noise = rng.normal(0, 1.6, (h, w)).astype(np.float32)
        base = out.astype(np.float32)
        alpha = stain[:, :, None] / 255.0
        base -= alpha * 18.0
        base += alpha * noise[:, :, None]
        out = np.clip(base, 0, 255).astype(np.uint8)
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
    # A base demo deve ser reprodutível. Sem limpeza, imagens antigas/augmentadas
    # ficam misturadas ao novo conjunto e contaminam treinamento/ensaio.
    if base.exists():
        shutil.rmtree(base)
    pastas = [base / "train" / "good", base / "test" / "good", base / "test" / "risco", base / "test" / "mancha", base / "test" / "deformacao"]
    for pasta in pastas:
        pasta.mkdir(parents=True, exist_ok=True)

    for i in range(total_boas):
        img = _desenhar_porca_base(angulo=float(rng.uniform(-18, 18)))
        ruido = rng.normal(0, 3, img.shape).astype(np.int16)
        img = np.clip(img.astype(np.int16) + ruido, 0, 255).astype(np.uint8)
        pasta = base / ("train/good" if i < int(total_boas * 0.65) else "test/good")
        imwrite_unicode(pasta / f"good_{i:03d}.png", img)

    tipos = ["risco", "mancha", "deformacao"]
    for i in range(total_defeitos):
        tipo = tipos[i % len(tipos)]
        img = _desenhar_porca_base(angulo=float(rng.uniform(-18, 18)))
        img = _aplicar_defeito(img, tipo, rng)
        imwrite_unicode(base / "test" / tipo / f"{tipo}_{i:03d}.png", img)

    return base
