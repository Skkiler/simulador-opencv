"""Pipeline OpenCV real para inspeção visual e metrológica.

Cada chamada de ``inspecionar`` lê a imagem, segmenta a peça, mede atributos de
forma/tamanho/deformação em tons de cinza e calcula a decisão visual. O jogo usa
esse processamento no estágio de câmera, portanto a máquina não usa resposta
pré-simulada para visão computacional.
"""
from __future__ import annotations

import json
import math
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List

import numpy as np

try:
    import cv2
except Exception:  # pragma: no cover
    cv2 = None

from src.domain.entities import AmostraPeca, ResultadoVisao
from src.domain.value_objects import AtributosGeometricos, PerfilReferenciaVisual
from src.interfaces.inspectors import InspetorVisao

PESOS = {
    "area_externa": 0.65,
    "razao_area_vazada": 1.45,
    "circularidade": 1.00,
    "proporcao_caixa": 0.85,
    "largura_px": 0.75,
    "altura_px": 0.75,
    "diametro_equivalente_px": 0.80,
    "solidez": 1.25,
    "extensao": 0.90,
    "deformacao_contorno": 1.55,
    "densidade_bordas": 1.35,
    "contraste_local": 1.10,
    "assimetria_horizontal": 1.05,
    "score_textura": 1.35,
    "linearidade_riscos": 1.55,
    "razao_contorno_hull": 0.95,
    "quantidade_furos": 1.65,
}


@dataclass(slots=True)
class _MascaraCandidata:
    metodo: str
    mascara: np.ndarray
    nota: float


class OpenCVVisionInspector(InspetorVisao):
    def __init__(self, perfil: PerfilReferenciaVisual | None = None, margem_relativa: float = 0.18):
        if cv2 is None:
            raise RuntimeError("OpenCV não está instalado. Instale com: pip install opencv-python")
        self.perfil = perfil or PerfilReferenciaVisual(pesos_atributos=PESOS.copy())
        self.margem_relativa = margem_relativa

    def calibrar(self, amostras_conformes: Iterable[AmostraPeca]) -> PerfilReferenciaVisual:
        attrs_validos: List[AtributosGeometricos] = []
        for amostra in amostras_conformes:
            attrs, _, _, _ = self._extrair_atributos(amostra.caminho_imagem)
            if attrs.area_externa > 50 and attrs.quantidade_furos >= 1:
                attrs_validos.append(attrs)
        if not attrs_validos:
            raise ValueError("Nenhuma imagem conforme válida foi encontrada para calibração.")

        matriz = [a.como_dict() for a in attrs_validos]
        limites: dict[str, tuple[float, float]] = {}
        medias: dict[str, float] = {}
        desvios: dict[str, float] = {}
        for chave in matriz[0].keys():
            valores = np.array([m[chave] for m in matriz], dtype=float)
            centro = float(np.median(valores))
            mad = float(np.median(np.abs(valores - centro)))
            desvio = max(1.4826 * mad, float(np.std(valores)), abs(centro) * self.margem_relativa, 1e-6)
            if chave == "quantidade_furos":
                limites[chave] = (1.0, max(1.0, float(np.max(valores)) + 0.1))
            elif chave in {"densidade_bordas", "contraste_local", "deformacao_contorno", "score_textura", "assimetria_horizontal", "linearidade_riscos"}:
                # Defeitos superficiais aparecem como aumento desses sinais. A faixa inferior
                # é permissiva; a superior é mais técnica para detectar risco/mancha/deformação.
                limites[chave] = (max(0.0, centro - 2.8 * desvio), centro + 1.85 * desvio)
            else:
                limites[chave] = (centro - 2.25 * desvio, centro + 2.25 * desvio)
            medias[chave] = centro
            desvios[chave] = desvio

        self.perfil = PerfilReferenciaVisual(
            limites=limites,
            media_atributos=medias,
            desvios_atributos=desvios,
            pesos_atributos=PESOS.copy(),
            limiar_score_anomalia=0.055,
            total_amostras_calibracao=len(attrs_validos),
        )
        return self.perfil

    def salvar_perfil(self, caminho: Path) -> Path:
        caminho.parent.mkdir(parents=True, exist_ok=True)
        caminho.write_text(json.dumps({
            "limites": self.perfil.limites,
            "media_atributos": self.perfil.media_atributos,
            "desvios_atributos": self.perfil.desvios_atributos,
            "pesos_atributos": self.perfil.pesos_atributos,
            "limiar_score_anomalia": self.perfil.limiar_score_anomalia,
            "total_amostras_calibracao": self.perfil.total_amostras_calibracao,
        }, ensure_ascii=False, indent=2), encoding="utf-8")
        return caminho

    @staticmethod
    def carregar_perfil(caminho: Path) -> PerfilReferenciaVisual:
        dados = json.loads(Path(caminho).read_text(encoding="utf-8"))
        return PerfilReferenciaVisual(
            limites={k: tuple(v) for k, v in dados.get("limites", {}).items()},
            media_atributos=dados.get("media_atributos", {}),
            desvios_atributos=dados.get("desvios_atributos", {}),
            pesos_atributos=dados.get("pesos_atributos", PESOS.copy()),
            limiar_score_anomalia=float(dados.get("limiar_score_anomalia", 0.055)),
            total_amostras_calibracao=int(dados.get("total_amostras_calibracao", 0)),
        )

    def inspecionar(self, amostra: AmostraPeca) -> ResultadoVisao:
        t0 = time.perf_counter()
        attrs, _mask, observacoes, metodo = self._extrair_atributos(amostra.caminho_imagem)
        dt = time.perf_counter() - t0
        if attrs.area_externa <= 0:
            return ResultadoVisao(False, False, False, False, 1.0, 0.0, attrs, ["Peça não detectada.", *observacoes], metodo, round(dt, 5))
        score, motivos = self._calcular_score(attrs)
        furo_ok = attrs.quantidade_furos >= 1 and attrs.razao_area_vazada > 0.025
        geometria_ok = furo_ok and score <= self.perfil.limiar_score_anomalia
        integridade_ok = score <= self.perfil.limiar_score_anomalia
        if not furo_ok:
            motivos.insert(0, "Furo central não detectado ou área vazada insuficiente.")
        return ResultadoVisao(
            peca_detectada=True,
            furo_detectado=furo_ok,
            geometria_ok=geometria_ok,
            integridade_ok=integridade_ok,
            score_anomalia=round(score, 5),
            score_confianca=round(max(0.0, min(1.0, 1.0 - score)), 5),
            atributos=attrs,
            observacoes=observacoes + motivos[:5],
            metodo_segmentacao=metodo,
            tempo_processamento_s=round(dt, 5),
        )

    def _calcular_score(self, attrs: AtributosGeometricos) -> tuple[float, list[str]]:
        if not self.perfil.limites:
            return 0.0, ["Perfil não calibrado."]
        soma = 0.0
        total = 0.0
        criticos = {"deformacao_contorno", "densidade_bordas", "score_textura", "linearidade_riscos", "solidez", "razao_area_vazada", "quantidade_furos"}
        motivos: list[str] = []
        for nome, valor in attrs.como_dict().items():
            if nome not in self.perfil.limites:
                continue
            minimo, maximo = self.perfil.limites[nome]
            peso = self.perfil.peso(nome)
            total += peso
            centro = self.perfil.media_atributos.get(nome, (minimo + maximo) / 2)
            escala = max(self.perfil.desvios_atributos.get(nome, abs(maximo - minimo) / 4), 1e-6)
            if minimo <= valor <= maximo:
                # Para sinais críticos de superfície, ficar muito perto do limite superior
                # já conta como leve alerta, pois defeitos sutis podem não ultrapassar a faixa.
                if nome in criticos and maximo > centro and valor > centro:
                    desvio = min(0.22, max(0.0, (valor - centro) / max(maximo - centro, 1e-6)) * 0.16)
                else:
                    desvio = 0.0
            else:
                desvio = min(1.0, abs(valor - centro) / (3.3 * escala))
                if nome in criticos:
                    desvio = min(1.0, desvio * 1.25 + 0.06)
                motivos.append(f"{nome} fora do perfil ({valor:.3f}; ref {minimo:.3f}-{maximo:.3f}).")
            soma += desvio * peso
        return float(soma / total) if total else 0.0, motivos

    def _extrair_atributos(self, caminho_imagem: Path) -> tuple[AtributosGeometricos, np.ndarray | None, list[str], str]:
        img = cv2.imread(str(caminho_imagem))
        if img is None:
            return AtributosGeometricos(), None, [f"Imagem não pôde ser lida: {caminho_imagem}"], "erro_leitura"
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        gray_eq = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(gray)
        blur = cv2.GaussianBlur(gray_eq, (5, 5), 0)
        candidatos = self._gerar_mascaras(blur)
        if not candidatos:
            return AtributosGeometricos(), None, ["Nenhuma máscara válida."], "sem_mascara"
        melhor = max(candidatos, key=lambda c: c.nota)
        attrs, obs = self._atributos_da_mascara(gray_eq, melhor.mascara)
        return attrs, melhor.mascara, obs, melhor.metodo

    def _gerar_mascaras(self, gray: np.ndarray) -> list[_MascaraCandidata]:
        _, otsu = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        _, tri = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_TRIANGLE)
        adapt = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 41, 2)
        adapt_m = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, 35, 3)
        metodos = [
            ("otsu", otsu), ("otsu_inv", cv2.bitwise_not(otsu)),
            ("triangle", tri), ("triangle_inv", cv2.bitwise_not(tri)),
            ("adapt_gauss", adapt), ("adapt_gauss_inv", cv2.bitwise_not(adapt)),
            ("adapt_mean", adapt_m), ("adapt_mean_inv", cv2.bitwise_not(adapt_m)),
        ]
        kernel = np.ones((3, 3), np.uint8)
        out = []
        for nome, mascara in metodos:
            m = cv2.morphologyEx(mascara, cv2.MORPH_OPEN, kernel, iterations=1)
            m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, kernel, iterations=2)
            m = cv2.medianBlur(m, 3)
            nota = self._pontuar_mascara(m)
            if nota > 0:
                out.append(_MascaraCandidata(nome, m, nota))
        return out

    def _pontuar_mascara(self, mascara: np.ndarray) -> float:
        contornos, hierarquia = cv2.findContours(mascara, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
        if not contornos:
            return 0.0
        h, w = mascara.shape[:2]
        areas = [cv2.contourArea(c) for c in contornos]
        idx = int(np.argmax(areas)); area = float(areas[idx])
        taxa = area / max(float(h * w), 1.0)
        if taxa < 0.015 or taxa > 0.72:
            return 0.0
        per = cv2.arcLength(contornos[idx], True)
        circ = (4 * math.pi * area) / max(per * per, 1e-6)
        furos = 0
        if hierarquia is not None:
            for i, hi in enumerate(hierarquia[0]):
                if int(hi[3]) == idx and cv2.contourArea(contornos[i]) > area * 0.008:
                    furos += 1
        x, y, ww, hh = cv2.boundingRect(contornos[idx])
        aspect = ww / max(hh, 1)
        aspect_score = max(0.0, 1.0 - min(1.0, abs(aspect - 1.0) / 0.85)) * 0.16
        return max(0.0, (1.0 - min(1.0, abs(taxa - 0.22) / 0.35)) + (0.30 if furos else -0.12) + min(1.0, circ) * 0.22 + aspect_score)

    def _atributos_da_mascara(self, gray: np.ndarray, mascara: np.ndarray) -> tuple[AtributosGeometricos, list[str]]:
        contornos, hierarquia = cv2.findContours(mascara, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
        if not contornos:
            return AtributosGeometricos(), ["Nenhum contorno encontrado."]
        areas = [cv2.contourArea(c) for c in contornos]
        idx = int(np.argmax(areas)); maior = contornos[idx]
        area = float(areas[idx]); per = float(cv2.arcLength(maior, True))
        if area < 50:
            return AtributosGeometricos(), ["Contorno dominante muito pequeno."]
        m = cv2.moments(maior)
        cx = float(m["m10"] / m["m00"]) if m["m00"] else 0.0
        cy = float(m["m01"] / m["m00"]) if m["m00"] else 0.0
        x, y, w, h = cv2.boundingRect(maior)
        hull = cv2.convexHull(maior)
        hull_area = float(cv2.contourArea(hull))
        area_interna = 0.0; furos = 0
        if hierarquia is not None:
            for i, hi in enumerate(hierarquia[0]):
                if int(hi[3]) == idx:
                    a = float(cv2.contourArea(contornos[i]))
                    if a > area * 0.008:
                        area_interna += a; furos += 1
        mask_obj = np.zeros_like(mascara)
        cv2.drawContours(mask_obj, [maior], -1, 255, -1)
        # A análise superficial usa apenas o material: o furo central é removido
        # para evitar que sombras no vazio sejam interpretadas como defeito.
        if hierarquia is not None:
            for i, hi in enumerate(hierarquia[0]):
                if int(hi[3]) == idx:
                    a = float(cv2.contourArea(contornos[i]))
                    if a > area * 0.008:
                        cv2.drawContours(mask_obj, contornos, i, 0, -1)
        pixels = gray[mask_obj > 0]
        recorte = gray[y:y+h, x:x+w]; mask_rec = mask_obj[y:y+h, x:x+w]
        bordas = cv2.Canny(recorte, 45, 120)
        bordas_material = cv2.bitwise_and(bordas, mask_rec)
        linhas = cv2.HoughLinesP(bordas_material, 1, np.pi / 180, threshold=18, minLineLength=max(10, int(min(w, h) * 0.12)), maxLineGap=4)
        comprimento_linhas = 0.0
        if linhas is not None:
            for line in linhas[:24]:
                x1, y1, x2, y2 = line[0]
                comprimento_linhas += float(((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5)
        linearidade = float(min(1.0, comprimento_linhas / max(math.sqrt(area) * 3.0, 1e-6)))
        lap = cv2.Laplacian(recorte, cv2.CV_64F)
        dens_bordas = float(np.mean(bordas_material[mask_rec > 0] > 0)) if np.any(mask_rec > 0) else 0.0
        contraste = float(np.std(lap[mask_rec > 0])) if np.any(mask_rec > 0) else 0.0
        metade = max(1, w // 2)
        esq = float(np.sum(mask_rec[:, :metade] > 0)); dir = float(np.sum(mask_rec[:, metade:] > 0))
        assim = abs(esq - dir) / max(esq + dir, 1.0)
        circularidade = float((4 * math.pi * area) / max(per * per, 1e-6))
        solidez = float(area / max(hull_area, 1e-6))
        extensao = float(area / max(w * h, 1e-6))
        razao_hull = float(per / max(cv2.arcLength(hull, True), 1e-6))
        deform = float(max(0.0, 1.0 - solidez) + abs(1.0 - circularidade) * 0.35 + assim * 0.30 + max(0.0, razao_hull - 1.0) * 0.25)
        desvio_int = float(np.std(pixels)) if pixels.size else 0.0
        residual = cv2.absdiff(recorte, cv2.GaussianBlur(recorte, (15, 15), 0))
        residual_material = residual[mask_rec > 0]
        residual_p95 = float(np.percentile(residual_material, 95)) if residual_material.size else 0.0
        residual_ratio = float(np.mean(residual_material > max(10.0, residual_p95 * 0.55))) if residual_material.size else 0.0
        textura = float(dens_bordas * 2.0 + contraste / 255.0 + desvio_int / 255.0 + residual_p95 / 170.0 + residual_ratio * 0.45)
        return AtributosGeometricos(
            area_externa=area, area_interna=area_interna, razao_area_vazada=float(area_interna/max(area,1e-6)),
            perimetro=per, circularidade=circularidade, proporcao_caixa=float(w/max(h,1)), centroide_x=cx, centroide_y=cy,
            media_intensidade=float(np.mean(pixels)) if pixels.size else 0.0, desvio_intensidade=desvio_int,
            quantidade_furos=furos, area_bbox=float(w*h), largura_px=float(w), altura_px=float(h), diametro_equivalente_px=float(math.sqrt(4*area/math.pi)),
            solidez=solidez, extensao=extensao, deformacao_contorno=deform, densidade_bordas=dens_bordas,
            contraste_local=contraste, assimetria_horizontal=assim, score_textura=textura, linearidade_riscos=linearidade, razao_contorno_hull=razao_hull,
        ), []
