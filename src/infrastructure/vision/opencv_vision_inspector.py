<<<<<<< HEAD
"""Pipeline OpenCV real para inspeção visual e metrológica.

Cada chamada de ``inspecionar`` lê a imagem, segmenta a peça, mede atributos de
forma/tamanho/deformação em tons de cinza e calcula a decisão visual. O jogo usa
esse processamento no estágio de câmera, portanto a máquina não usa resposta
pré-simulada para visão computacional.
=======
"""Pipeline de visão computacional com OpenCV.

A implementação usa técnicas clássicas e transparentes: normalização de imagem,
limiarização por múltiplas estratégias, operações morfológicas, contornos,
momentos, atributos geométricos e score robusto por desvio em relação a peças
conformes. O objetivo não é ocultar a decisão em um modelo caixa-preta, mas
fornecer um inspetor explicável para o relatório técnico.
>>>>>>> 5b469796278c0b3b1eee7c98c36312681a6dd212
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
    "quantidade_furos": 1.65,
}


@dataclass(slots=True)
class _MascaraCandidata:
    metodo: str
    mascara: np.ndarray
    nota: float


PESOS_PADRAO = {
    "area_externa": 0.70,
    "area_interna": 1.10,
    "razao_area_vazada": 1.45,
    "perimetro": 0.70,
    "circularidade": 1.00,
    "proporcao_caixa": 0.85,
    "media_intensidade": 0.50,
    "desvio_intensidade": 1.20,
    "quantidade_furos": 1.60,
    "solidez": 1.45,
    "densidade_bordas": 1.35,
    "contraste_local": 1.10,
    "assimetria_horizontal": 0.85,
}


class OpenCVVisionInspector(InspetorVisao):
<<<<<<< HEAD
=======
    """Inspetor visual baseado em OpenCV e regras geométricas robustas.

    A versão anterior dependia de uma única máscara por Otsu. Esta versão avalia
    múltiplas segmentações e escolhe a que melhor representa uma peça com área
    plausível, contorno dominante e furo interno. Isso melhora a estabilidade em
    imagens com fundo claro, fundo escuro, brilho metálico ou pequenas variações
    de iluminação.
    """

>>>>>>> 5b469796278c0b3b1eee7c98c36312681a6dd212
    def __init__(self, perfil: PerfilReferenciaVisual | None = None, margem_relativa: float = 0.18):
        if cv2 is None:
            raise RuntimeError("OpenCV não está instalado. Instale com: pip install opencv-python")
        self.perfil = perfil or PerfilReferenciaVisual(pesos_atributos=PESOS.copy())
        self.margem_relativa = margem_relativa

    def calibrar(self, amostras_conformes: Iterable[AmostraPeca]) -> PerfilReferenciaVisual:
<<<<<<< HEAD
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
            elif chave in {"densidade_bordas", "contraste_local", "deformacao_contorno", "score_textura", "assimetria_horizontal"}:
                limites[chave] = (max(0.0, centro - 2.5 * desvio), centro + 2.15 * desvio)
            else:
                limites[chave] = (centro - 2.35 * desvio, centro + 2.35 * desvio)
            medias[chave] = centro
            desvios[chave] = desvio
=======
        """Calcula faixas de referência usando somente imagens conformes.

        A calibração usa percentis e desvio absoluto mediano aproximado. Essa
        combinação torna o perfil menos sensível a uma imagem conforme atípica e
        permite que o score final penalize desvios proporcionais, não apenas
        aprovações/reprovações binárias.
        """
        atributos: List[AtributosGeometricos] = []
        for amostra in amostras_conformes:
            attrs, _, obs = self._extrair_atributos(amostra.caminho_imagem)
            if attrs.area_externa > 0 and attrs.quantidade_furos >= 1:
                atributos.append(attrs)

        if not atributos:
            raise ValueError("Nenhuma imagem conforme válida foi encontrada para calibração.")

        matriz = [a.como_dict() for a in atributos]
        chaves = list(matriz[0].keys())
        limites: dict[str, tuple[float, float]] = {}
        medias: dict[str, float] = {}
        pesos: dict[str, float] = {}

        for chave in chaves:
            valores = np.array([m[chave] for m in matriz], dtype=float)
            mediana = float(np.median(valores))
            medias[chave] = float(np.mean(valores))
            pesos[chave] = PESOS_PADRAO.get(chave, 1.0)
>>>>>>> 5b469796278c0b3b1eee7c98c36312681a6dd212

            if chave == "quantidade_furos":
                # Para metal_nut/porca, espera-se pelo menos um furo central.
                limites[chave] = (1.0, max(1.0, float(np.max(valores)) + 0.1))
                continue

            p05, p95 = np.percentile(valores, [5, 95])
            mad = float(np.median(np.abs(valores - mediana)))
            faixa_minima = max(abs(mediana) * self.margem_relativa, mad * 3.0, 1e-6)
            minimo = min(float(p05), mediana - faixa_minima)
            maximo = max(float(p95), mediana + faixa_minima)
            limites[chave] = (minimo, maximo)

        # Quanto maior a dificuldade/rigor, menor tende a ser margem_relativa.
        limiar = 0.50 if self.margem_relativa <= 0.13 else 0.58 if self.margem_relativa <= 0.20 else 0.66
        self.perfil = PerfilReferenciaVisual(
            limites=limites,
            media_atributos=medias,
<<<<<<< HEAD
            desvios_atributos=desvios,
            pesos_atributos=PESOS.copy(),
            limiar_score_anomalia=0.24,
            total_amostras_calibracao=len(attrs_validos),
=======
            pesos_atributos=pesos,
            limiar_score_anomalia=limiar,
            total_amostras_calibracao=len(atributos),
>>>>>>> 5b469796278c0b3b1eee7c98c36312681a6dd212
        )
        return self.perfil

    def salvar_perfil(self, caminho: Path) -> Path:
        caminho.parent.mkdir(parents=True, exist_ok=True)
        caminho.write_text(json.dumps({
            "limites": self.perfil.limites,
            "media_atributos": self.perfil.media_atributos,
<<<<<<< HEAD
            "desvios_atributos": self.perfil.desvios_atributos,
=======
>>>>>>> 5b469796278c0b3b1eee7c98c36312681a6dd212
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
<<<<<<< HEAD
            desvios_atributos=dados.get("desvios_atributos", {}),
            pesos_atributos=dados.get("pesos_atributos", PESOS.copy()),
            limiar_score_anomalia=float(dados.get("limiar_score_anomalia", 0.24)),
=======
            pesos_atributos=dados.get("pesos_atributos", {}),
            limiar_score_anomalia=float(dados.get("limiar_score_anomalia", 0.58)),
>>>>>>> 5b469796278c0b3b1eee7c98c36312681a6dd212
            total_amostras_calibracao=int(dados.get("total_amostras_calibracao", 0)),
        )

    def inspecionar(self, amostra: AmostraPeca) -> ResultadoVisao:
        t0 = time.perf_counter()
        attrs, _mask, observacoes, metodo = self._extrair_atributos(amostra.caminho_imagem)
        dt = time.perf_counter() - t0
        if attrs.area_externa <= 0:
<<<<<<< HEAD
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
        motivos: list[str] = []
=======
            return ResultadoVisao(False, False, False, False, 1.0, 0.0, attrs, ["Peça não detectada no campo visual."])

        desvios: list[float] = []
        pesos: list[float] = []
        atributos_criticos_fora = []
>>>>>>> 5b469796278c0b3b1eee7c98c36312681a6dd212
        for nome, valor in attrs.como_dict().items():
            if nome not in self.perfil.limites:
                continue
            minimo, maximo = self.perfil.limites[nome]
<<<<<<< HEAD
            peso = self.perfil.peso(nome)
            total += peso
            if minimo <= valor <= maximo:
                desvio = 0.0
            else:
                centro = self.perfil.media_atributos.get(nome, (minimo + maximo) / 2)
                escala = max(self.perfil.desvios_atributos.get(nome, abs(maximo - minimo) / 4), 1e-6)
                desvio = min(1.0, abs(valor - centro) / (4.0 * escala))
                motivos.append(f"{nome} fora do perfil ({valor:.3f}; ref {minimo:.3f}-{maximo:.3f}).")
            soma += desvio * peso
        return float(soma / total) if total else 0.0, motivos

    def _extrair_atributos(self, caminho_imagem: Path) -> tuple[AtributosGeometricos, np.ndarray | None, list[str], str]:
=======
            centro = float(self.perfil.media_atributos.get(nome, (minimo + maximo) / 2))
            escala = max(abs(maximo - minimo) / 2, abs(centro) * 0.03, 1e-6)
            if minimo <= valor <= maximo:
                desvio = 0.0
            else:
                distancia = min(abs(valor - minimo), abs(valor - maximo))
                desvio = min(1.0, distancia / escala)
                if nome in {"razao_area_vazada", "quantidade_furos", "solidez", "densidade_bordas", "desvio_intensidade"}:
                    atributos_criticos_fora.append(nome)
            peso = self.perfil.peso(nome)
            desvios.append(desvio * peso)
            pesos.append(peso)

        score_anomalia = float(sum(desvios) / max(sum(pesos), 1e-6)) if desvios else 0.0
        furo_detectado = attrs.quantidade_furos >= 1 and attrs.razao_area_vazada > 0.025
        geometria_ok = furo_detectado and score_anomalia <= self.perfil.limiar_score_anomalia

        # Integridade usa score geral + sinais visuais mais sensíveis a risco/mancha/deformação.
        integridade_ok = score_anomalia <= self.perfil.limiar_score_anomalia and len(atributos_criticos_fora) <= 1
        confianca = max(0.0, min(1.0, 1.0 - score_anomalia * 0.92))

        if not furo_detectado:
            observacoes.append("Furo central não detectado ou área vazada insuficiente.")
        if not geometria_ok:
            observacoes.append("Geometria fora das faixas calibradas com peças conformes.")
        if atributos_criticos_fora:
            observacoes.append("Atributos críticos fora do perfil: " + ", ".join(sorted(set(atributos_criticos_fora))))
        if not integridade_ok:
            observacoes.append("Integridade visual reprovada por desvio acumulado ou textura/contorno atípico.")

        return ResultadoVisao(
            peca_detectada=True,
            furo_detectado=furo_detectado,
            geometria_ok=geometria_ok,
            integridade_ok=integridade_ok,
            score_anomalia=round(score_anomalia, 4),
            score_confianca=round(confianca, 4),
            atributos=attrs,
            observacoes=observacoes,
        )

    def _extrair_atributos(self, caminho_imagem: Path) -> tuple[AtributosGeometricos, np.ndarray | None, list[str]]:
        observacoes: list[str] = []
>>>>>>> 5b469796278c0b3b1eee7c98c36312681a6dd212
        img = cv2.imread(str(caminho_imagem))
        if img is None:
            return AtributosGeometricos(), None, [f"Imagem não pôde ser lida: {caminho_imagem}"], "erro_leitura"
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
<<<<<<< HEAD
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
        adapt = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 41, 2)
        metodos = [("otsu", otsu), ("otsu_inv", cv2.bitwise_not(otsu)), ("adapt", adapt), ("adapt_inv", cv2.bitwise_not(adapt))]
        kernel = np.ones((3, 3), np.uint8)
        out = []
        for nome, mascara in metodos:
            m = cv2.morphologyEx(mascara, cv2.MORPH_OPEN, kernel, iterations=1)
            m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, kernel, iterations=2)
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
        return max(0.0, (1.0 - min(1.0, abs(taxa - 0.22) / 0.35)) + (0.28 if furos else -0.10) + min(1.0, circ) * 0.22)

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
        mask_obj = np.zeros_like(mascara); cv2.drawContours(mask_obj, [maior], -1, 255, -1)
        pixels = gray[mask_obj > 0]
        recorte = gray[y:y+h, x:x+w]; mask_rec = mask_obj[y:y+h, x:x+w]
        bordas = cv2.Canny(recorte, 45, 120)
        lap = cv2.Laplacian(recorte, cv2.CV_64F)
        dens_bordas = float(np.mean(bordas[mask_rec > 0] > 0)) if np.any(mask_rec > 0) else 0.0
        contraste = float(np.std(lap[mask_rec > 0])) if np.any(mask_rec > 0) else 0.0
        metade = max(1, w // 2)
        esq = float(np.sum(mask_rec[:, :metade] > 0)); dir = float(np.sum(mask_rec[:, metade:] > 0))
        assim = abs(esq - dir) / max(esq + dir, 1.0)
        circularidade = float((4 * math.pi * area) / max(per * per, 1e-6))
        solidez = float(area / max(hull_area, 1e-6))
        extensao = float(area / max(w * h, 1e-6))
        deform = float(max(0.0, 1.0 - solidez) + abs(1.0 - circularidade) * 0.35 + assim * 0.30)
        desvio_int = float(np.std(pixels)) if pixels.size else 0.0
        textura = float(dens_bordas * 2.0 + contraste / 255.0 + desvio_int / 255.0)
        return AtributosGeometricos(
            area_externa=area, area_interna=area_interna, razao_area_vazada=float(area_interna/max(area,1e-6)),
            perimetro=per, circularidade=circularidade, proporcao_caixa=float(w/max(h,1)), centroide_x=cx, centroide_y=cy,
            media_intensidade=float(np.mean(pixels)) if pixels.size else 0.0, desvio_intensidade=desvio_int,
            quantidade_furos=furos, area_bbox=float(w*h), largura_px=float(w), altura_px=float(h), diametro_equivalente_px=float(math.sqrt(4*area/math.pi)),
            solidez=solidez, extensao=extensao, deformacao_contorno=deform, densidade_bordas=dens_bordas,
            contraste_local=contraste, assimetria_horizontal=assim, score_textura=textura,
        ), []
=======
        gray = cv2.GaussianBlur(gray, (5, 5), 0)
        gray_eq = cv2.equalizeHist(gray)

        candidatos = self._gerar_mascaras(gray, gray_eq)
        melhor = None
        melhor_pontuacao = -1e9
        melhor_obs: list[str] = []
        for nome, mascara in candidatos:
            attrs, obs = self._atributos_da_mascara(gray_eq, mascara)
            if attrs.area_externa <= 0:
                continue
            taxa = float(np.mean(mascara > 0))
            pontuacao = 0.0
            pontuacao += min(attrs.area_externa / max(gray.size * 0.25, 1), 1.0) * 2.0
            pontuacao += 1.5 if attrs.quantidade_furos >= 1 else -1.0
            pontuacao += 1.0 if 0.35 <= attrs.proporcao_caixa <= 2.2 else -0.8
            pontuacao += 1.0 if 0.05 <= taxa <= 0.75 else -1.3
            pontuacao += attrs.solidez * 0.8
            if pontuacao > melhor_pontuacao:
                melhor_pontuacao = pontuacao
                melhor = (attrs, mascara)
                melhor_obs = [f"Máscara selecionada: {nome}."] + obs

        if melhor is None:
            return AtributosGeometricos(), None, ["Nenhum contorno encontrado em múltiplas estratégias de segmentação."]
        return melhor[0], melhor[1], observacoes + melhor_obs

    def _gerar_mascaras(self, gray: np.ndarray, gray_eq: np.ndarray) -> list[tuple[str, np.ndarray]]:
        mascaras: list[tuple[str, np.ndarray]] = []
        fontes = [("gray", gray), ("eq", gray_eq)]
        for prefixo, fonte in fontes:
            _, otsu = cv2.threshold(fonte, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            mascaras.append((f"{prefixo}_otsu", otsu))
            mascaras.append((f"{prefixo}_otsu_inv", cv2.bitwise_not(otsu)))
            adapt = cv2.adaptiveThreshold(fonte, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 35, 4)
            mascaras.append((f"{prefixo}_adapt", adapt))
            mascaras.append((f"{prefixo}_adapt_inv", cv2.bitwise_not(adapt)))
        return [(nome, self._limpar_mascara(m)) for nome, m in mascaras]

    def _limpar_mascara(self, mascara: np.ndarray) -> np.ndarray:
        kernel = np.ones((3, 3), np.uint8)
        m = cv2.morphologyEx(mascara, cv2.MORPH_OPEN, kernel, iterations=1)
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, kernel, iterations=2)
        return m

    def _atributos_da_mascara(self, gray: np.ndarray, mascara: np.ndarray) -> tuple[AtributosGeometricos, list[str]]:
        obs: list[str] = []
        contornos, hierarquia = cv2.findContours(mascara, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
        if not contornos:
            return AtributosGeometricos(), ["Nenhum contorno encontrado."]

        areas = [cv2.contourArea(c) for c in contornos]
        idx_maior = int(np.argmax(areas))
        maior = contornos[idx_maior]
        area_ext = float(areas[idx_maior])
        perimetro = float(cv2.arcLength(maior, True))
        if area_ext < 50:
            return AtributosGeometricos(), ["Maior contorno muito pequeno para representar uma peça."]

        momentos = cv2.moments(maior)
        cx = float(momentos["m10"] / momentos["m00"]) if momentos["m00"] else 0.0
        cy = float(momentos["m01"] / momentos["m00"]) if momentos["m00"] else 0.0
        x, y, w, h = cv2.boundingRect(maior)
        proporcao = float(w / max(h, 1))
        circularidade = float((4 * math.pi * area_ext) / max(perimetro * perimetro, 1e-6))
        hull = cv2.convexHull(maior)
        area_hull = float(cv2.contourArea(hull))
        solidez = float(area_ext / max(area_hull, 1e-6))

        area_interna = 0.0
        qtd_furos = 0
        if hierarquia is not None:
            hier = hierarquia[0]
            for i, c in enumerate(contornos):
                parent = int(hier[i][3])
                if parent == idx_maior:
                    a = float(cv2.contourArea(c))
                    if a > area_ext * 0.008:
                        area_interna += a
                        qtd_furos += 1

        razao_vazada = float(area_interna / max(area_ext, 1e-6))
        mascara_peca = np.zeros_like(mascara)
        cv2.drawContours(mascara_peca, [maior], -1, 255, -1)
        pixels_peca = gray[mascara_peca > 0]
        media_int = float(np.mean(pixels_peca)) if pixels_peca.size else 0.0
        desvio_int = float(np.std(pixels_peca)) if pixels_peca.size else 0.0
        lap = cv2.Laplacian(gray, cv2.CV_64F)
        contraste_local = float(np.std(lap[mascara_peca > 0])) if pixels_peca.size else 0.0
        edges = cv2.Canny(gray, 60, 150)
        densidade_bordas = float(np.count_nonzero(edges[mascara_peca > 0]) / max(np.count_nonzero(mascara_peca), 1))

        metade = mascara_peca.shape[1] // 2
        esquerda = float(np.count_nonzero(mascara_peca[:, :metade]))
        direita = float(np.count_nonzero(mascara_peca[:, metade:]))
        assimetria = abs(esquerda - direita) / max(esquerda + direita, 1.0)

        attrs = AtributosGeometricos(
            area_externa=area_ext,
            area_interna=area_interna,
            razao_area_vazada=razao_vazada,
            perimetro=perimetro,
            circularidade=circularidade,
            proporcao_caixa=proporcao,
            centroide_x=cx,
            centroide_y=cy,
            media_intensidade=media_int,
            desvio_intensidade=desvio_int,
            quantidade_furos=qtd_furos,
            solidez=solidez,
            densidade_bordas=densidade_bordas,
            contraste_local=contraste_local,
            assimetria_horizontal=assimetria,
        )
        return attrs, obs
>>>>>>> 5b469796278c0b3b1eee7c98c36312681a6dd212
