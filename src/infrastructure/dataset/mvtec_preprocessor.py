"""Preparação de imagens reais, catálogo e aumento realista.

As variações sintéticas foram desenhadas para afetar apenas a região material
segmentada da peça. Isso evita riscos/manchas no furo central ou no fundo escuro,
e produz defeitos mais próximos de inspeção em grayscale: riscos tendem a ser
sulcos escuros com leve borda clara; manchas alteram textura/contraste; e
amassamentos atuam como sombra local com pequena deformação visual.
"""
from __future__ import annotations

import csv
import math
import shutil
import tarfile
import zipfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np

try:
    import cv2
    try:
        cv2.setNumThreads(1)
        cv2.ocl.setUseOpenCL(False)
    except Exception:
        pass
except Exception:  # pragma: no cover
    cv2 = None

from src.infrastructure.io.opencv_io import imread_unicode, imwrite_unicode

EXTENSOES_IMAGEM = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff"}


@dataclass(slots=True)
class ResultadoPreparacaoDataset:
    destino: Path
    arquivos_processados: int
    arquivos_gerados: int
    observacao: str


class MVTecDatasetPreprocessor:
    def __init__(self, semente: int = 42):
        if cv2 is None:
            raise RuntimeError("OpenCV não está instalado. Instale com: pip install opencv-python")
        self.rng = np.random.default_rng(semente)

    def preparar_categoria(self, origem: Path, destino: Path, categoria: str = "metal_nut") -> ResultadoPreparacaoDataset:
        origem = Path(origem)
        destino = Path(destino)
        destino.mkdir(parents=True, exist_ok=True)
        tmp = destino / "_tmp_extraido"
        shutil.rmtree(tmp, ignore_errors=True)
        tmp.mkdir(parents=True, exist_ok=True)
        busca = origem
        if origem.is_file():
            self._extrair_arquivo(origem, tmp)
            busca = tmp
        cat = self._encontrar_categoria(busca, categoria)
        dest = destino / categoria
        shutil.rmtree(dest, ignore_errors=True)
        shutil.copytree(cat, dest)
        shutil.rmtree(tmp, ignore_errors=True)
        return ResultadoPreparacaoDataset(dest, len(list(self._iterar_imagens(dest))), 0, "categoria preparada")

    def limpar_gerados(self, raiz_categoria: Path | None = None, destino_catalogo: Path | None = None, remover_aug: bool = True) -> ResultadoPreparacaoDataset:
        """Remove imagens geradas pelo simulador.

        Remove o catálogo processado informado e, opcionalmente, pastas *_aug da
        categoria MVTec. Não apaga imagens originais em train/test.
        """
        removidos = 0
        if destino_catalogo is not None:
            destino_catalogo = Path(destino_catalogo)
            if destino_catalogo.exists():
                arquivos = len(list(destino_catalogo.rglob("*")))
                shutil.rmtree(destino_catalogo)
                removidos += arquivos
        if remover_aug and raiz_categoria is not None:
            raiz_categoria = Path(raiz_categoria)
            if raiz_categoria.exists():
                for pasta in list(raiz_categoria.rglob("*_aug")):
                    if pasta.is_dir():
                        arquivos = len(list(pasta.rglob("*")))
                        shutil.rmtree(pasta)
                        removidos += arquivos
        destino = Path(destino_catalogo or raiz_categoria or ".")
        return ResultadoPreparacaoDataset(destino, removidos, 0, "gerados removidos")

    def regenerar_catalogo_simulacao(self, raiz_categoria: Path, destino: Path, total: int = 120, variantes_por_real: int = 1, taxa_defeito_sintetico: float = 0.28, limpar_aug: bool = False) -> ResultadoPreparacaoDataset:
        """Limpa o catálogo anterior e gera uma fila nova com novas variações."""
        self.limpar_gerados(raiz_categoria, destino, remover_aug=limpar_aug)
        return self.criar_catalogo_simulacao(raiz_categoria, destino, total, variantes_por_real, taxa_defeito_sintetico)

    def criar_catalogo_simulacao(self, raiz_categoria: Path, destino: Path, total: int = 120, variantes_por_real: int = 1, taxa_defeito_sintetico: float = 0.28) -> ResultadoPreparacaoDataset:
        raiz_categoria = Path(raiz_categoria)
        destino = Path(destino)
        img_dir = destino / "imagens"
        shutil.rmtree(destino, ignore_errors=True)
        img_dir.mkdir(parents=True, exist_ok=True)
        fontes = self._coletar_fontes(raiz_categoria)
        if not fontes:
            raise FileNotFoundError(f"Nenhuma imagem encontrada em {raiz_categoria}")
        self.rng.shuffle(fontes)
        rows = []
        i = 0
        while len(rows) < total:
            origem, classe, tipo = fontes[i % len(fontes)]
            i += 1
            img = imread_unicode(origem)
            if img is None:
                continue
            img = self._normalizar_resolucao_simulacao(img)
            out = img.copy()
            classe_final = classe
            tipo_final = tipo
            status = "real_mvtec"
            transformacao = "nenhuma"
            severidade = 0.0
            afeta_geometria = "nao"
            afeta_textura = "nao"
            afeta_iluminacao = "nao"
            uso = "teste" if classe == "nao_conforme" else "calibracao"
            dif = 0.16 if classe == "conforme" else 0.58
            aplicar_variacao_camera = variantes_por_real > 0 and self.rng.random() < min(0.85, 0.45 + 0.18 * variantes_por_real)
            if aplicar_variacao_camera:
                out = self._variar_imagem_realista(out, tipo, "medio")
                status = "real_variada"
                transformacao = "perspectiva+iluminacao+foco"
                severidade = float(self.rng.uniform(0.10, 0.32))
                afeta_iluminacao = "sim"
            visibilidade_sintetica = 0.0
            if classe == "conforme" and self.rng.random() < taxa_defeito_sintetico:
                tipo_final = str(self.rng.choice([
                    "risco", "risco_curvo", "arranho_fino", "deformacao",
                    "mancha", "contaminacao", "micro_entalhe", "desgaste_borda",
                    "sulco_borda", "pitting", "opacidade_local"
                ]))
                base_sem_defeito = out.copy()
                melhor = None
                melhor_score = -1.0
                for tentativa in range(3):
                    intensidade = "forte" if tentativa >= 2 else "medio"
                    candidato = self._aplicar_defeito_sintetico(base_sem_defeito.copy(), tipo_final, intensidade)
                    score_vis = self._score_visibilidade_defeito(base_sem_defeito, candidato)
                    if score_vis > melhor_score:
                        melhor = candidato
                        melhor_score = score_vis
                    if score_vis >= 0.055:
                        break
                out = melhor if melhor is not None else out
                visibilidade_sintetica = max(0.0, float(melhor_score))
                classe_final = "nao_conforme"
                status = "sintetica_defeito_material"
                transformacao = tipo_final
                severidade = float(max(self.rng.uniform(0.48, 0.85), min(1.0, visibilidade_sintetica * 5.0)))
                afeta_textura = "sim"
                afeta_geometria = "sim" if tipo_final in {"deformacao", "micro_entalhe", "desgaste_borda", "sulco_borda"} else "nao"
                uso = "teste_estresse"
                dif = severidade
            nome = f"peca_{len(rows)+1:04d}_{classe_final}_{tipo_final}.png"
            rel = Path("imagens") / nome
            imwrite_unicode(destino / rel, out)
            massa = self._massa(classe_final)
            rows.append({
                "id_peca": f"P{len(rows)+1:04d}",
                "caminho_imagem": str(rel).replace("\\", "/"),
                "origem_real": str(origem).replace("\\", "/"),
                "classe_esperada": classe_final,
                "tipo_defeito": tipo_final,
                "massa_simulada_g": f"{massa:.3f}",
                "dificuldade_visual": f"{dif:.3f}",
                "status_catalogo": status,
                "transformacao_aplicada": transformacao,
                "severidade_sintetica": f"{severidade:.3f}",
                "afeta_geometria": afeta_geometria,
                "afeta_textura": afeta_textura,
                "afeta_iluminacao": afeta_iluminacao,
                "uso_metodologico": uso,
                "seed": str(int(self.rng.integers(0, 2_000_000_000))),
                "observacao_proveniencia": status,
                "visibilidade_sintetica": f"{visibilidade_sintetica:.4f}",
                "origem": str(origem).replace("\\", "/"),
            })
        with (destino / "manifest.csv").open("w", newline="", encoding="utf-8") as f:
            wr = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            wr.writeheader()
            wr.writerows(rows)
        return ResultadoPreparacaoDataset(destino, len(fontes), len(rows), "catálogo de simulação criado")

    def aumentar_categoria(self, raiz_categoria: Path, variantes_por_imagem: int = 2, incluir_treino: bool = False, intensidade: str = "medio") -> ResultadoPreparacaoDataset:
        raiz_categoria = Path(raiz_categoria)
        fontes = []
        for subset in ["test"] + (["train"] if incluir_treino else []):
            raiz = raiz_categoria / subset
            if raiz.exists():
                for pasta in sorted(p for p in raiz.iterdir() if p.is_dir() and not p.name.endswith("_aug")):
                    fontes.extend(self._iterar_imagens(pasta))
        ger = 0
        for imagem in fontes:
            img = imread_unicode(imagem)
            if img is None:
                continue
            dest = imagem.parent.parent / f"{imagem.parent.name}_aug"
            dest.mkdir(parents=True, exist_ok=True)
            tipo = self._normalizar_tipo(imagem.parent.name)
            for i in range(max(1, variantes_por_imagem)):
                aug = self._variar_imagem_realista(img, tipo, intensidade)
                if imagem.parent.name != "good" and self.rng.random() < 0.65:
                    aug = self._aplicar_defeito_sintetico(aug, tipo, intensidade)
                imwrite_unicode(dest / f"{imagem.stem}_aug_{i:02d}{imagem.suffix}", aug)
                ger += 1
        return ResultadoPreparacaoDataset(raiz_categoria, len(fontes), ger, "aumento realista concluído")

    def _coletar_fontes(self, raiz: Path):
        out = []
        for subset in ("test", "train"):
            rs = raiz / subset
            if not rs.exists():
                continue
            for pasta in sorted(p for p in rs.iterdir() if p.is_dir() and not p.name.endswith("_aug")):
                classe = "conforme" if pasta.name == "good" else "nao_conforme"
                tipo = self._normalizar_tipo(pasta.name)
                for img in self._iterar_imagens(pasta):
                    out.append((img, classe, tipo))
        return out

    @staticmethod
    def _normalizar_resolucao_simulacao(img, max_lado: int = 240):
        """Reduz imagens grandes para simulação/EXE mantendo proporção.

        O MVTec tem imagens de alta resolução; para a apresentação e para a
        primeira execução do executável, 320-360 px por lado preserva a leitura
        visual da peça e reduz muito o tempo de geração, treino e inspeção.
        """
        h, w = img.shape[:2]
        maior = max(h, w)
        if maior <= max_lado:
            return img
        escala = max_lado / float(maior)
        novo = (max(16, int(w * escala)), max(16, int(h * escala)))
        return cv2.resize(img, novo, interpolation=cv2.INTER_AREA)

    def _variar_imagem_realista(self, img, tipo="good", intensidade="medio"):
        h, w = img.shape[:2]
        mult = {"leve": 0.65, "medio": 1.0, "forte": 1.35}.get(intensidade, 1.0)
        out = img.copy()

        # Movimento de câmera/esteira: perspectiva e rotação muito pequenas.
        margem = int(3.2 * mult)
        src = np.float32([[0, 0], [w - 1, 0], [0, h - 1], [w - 1, h - 1]])
        dst = src + self.rng.uniform(-margem, margem, src.shape).astype(np.float32)
        out = cv2.warpPerspective(out, cv2.getPerspectiveTransform(src, dst), (w, h), borderMode=cv2.BORDER_REFLECT)
        mat = cv2.getRotationMatrix2D((w / 2, h / 2), float(self.rng.uniform(-4.0, 4.0) * mult), float(self.rng.uniform(0.975, 1.025)))
        mat[0, 2] += float(self.rng.uniform(-2.5, 2.5) * mult)
        mat[1, 2] += float(self.rng.uniform(-2.5, 2.5) * mult)
        out = cv2.warpAffine(out, mat, (w, h), borderMode=cv2.BORDER_REFLECT)

        # Câmera/iluminação: leve variação de foco, resolução e contraste.
        if self.rng.random() < 0.38:
            f = float(self.rng.uniform(0.68, 0.92))
            small = cv2.resize(out, (max(16, int(w * f)), max(16, int(h * f))), interpolation=cv2.INTER_AREA)
            out = cv2.resize(small, (w, h), interpolation=cv2.INTER_LINEAR)
        if self.rng.random() < 0.34:
            k = 3 if self.rng.random() < 0.88 else 5
            out = cv2.GaussianBlur(out, (k, k), 0)
        noise = self.rng.normal(0, float(self.rng.uniform(0.8, 3.6) * mult), out.shape).astype(np.int16)
        out = np.clip(out.astype(np.int16) + noise, 0, 255).astype(np.uint8)
        alpha = float(self.rng.uniform(0.94, 1.06))
        beta = float(self.rng.uniform(-6, 6) * mult)
        return np.clip(out.astype(np.float32) * alpha + beta, 0, 255).astype(np.uint8)

    def _aplicar_defeito_sintetico(self, img, tipo, intensidade="medio"):
        out = img.copy()
        h, w = out.shape[:2]
        material = self._mascara_material(out)
        material = cv2.erode(material, np.ones((3, 3), np.uint8), iterations=1)
        dist = cv2.distanceTransform((material > 0).astype(np.uint8), cv2.DIST_L2, 3)
        safe = np.where(dist > 3.0, 255, 0).astype(np.uint8)
        pts = np.column_stack(np.where(safe > 0))
        if pts.size == 0:
            pts = np.column_stack(np.where(material > 0))
        if pts.size == 0:
            return out
        mult = {"leve": 0.65, "medio": 1.0, "forte": 1.35}.get(intensidade, 1.0)

        def ponto_material():
            y, x = pts[int(self.rng.integers(0, len(pts)))]
            return int(x), int(y)

        def limitar_ao_material(x1, y1, x2, y2):
            # Se o ponto final cair fora da peça, reduz o segmento até voltar à região útil.
            for frac in np.linspace(1.0, 0.25, 12):
                xx = int(np.clip(x1 + (x2 - x1) * frac, 0, w - 1))
                yy = int(np.clip(y1 + (y2 - y1) * frac, 0, h - 1))
                if material[yy, xx] > 0:
                    return xx, yy
            return x1, y1

        tipo = self._normalizar_tipo(tipo)
        if tipo in {"risco", "risco_curvo", "arranho_fino"}:
            qtd = int(self.rng.integers(3, 7)) if tipo == "arranho_fino" else int(self.rng.integers(1, 3))
            for _ in range(qtd):
                scratch = np.zeros((h, w), dtype=np.uint8)
                x1, y1 = ponto_material()
                angle = float(self.rng.uniform(0, 2 * math.pi))
                length = int(self.rng.integers(max(14, w // 12), max(18, w // 4)) * mult)
                x2_raw = int(np.clip(x1 + math.cos(angle) * length, 0, w - 1))
                y2_raw = int(np.clip(y1 + math.sin(angle) * length, 0, h - 1))
                x2, y2 = limitar_ao_material(x1, y1, x2_raw, y2_raw)
                thickness = max(1, int(self.rng.integers(1, 3) * mult))
                if tipo == "risco_curvo":
                    xm = int((x1 + x2) / 2 + self.rng.uniform(-20, 20) * mult)
                    ym = int((y1 + y2) / 2 + self.rng.uniform(-20, 20) * mult)
                    curve = np.array([[x1, y1], [xm, ym], [x2, y2]], dtype=np.int32)
                    cv2.polylines(scratch, [curve], False, 255, thickness, cv2.LINE_AA)
                else:
                    cv2.line(scratch, (x1, y1), (x2, y2), 255, thickness, cv2.LINE_AA)
                scratch = cv2.bitwise_and(scratch, material)
                if not np.any(scratch):
                    continue
                # Sulco escuro + borda clara sutil, mais crível em grayscale metálico.
                dark = cv2.GaussianBlur(scratch, (3, 3), 0)
                rim = cv2.dilate(scratch, np.ones((3, 3), np.uint8), iterations=1)
                rim = cv2.subtract(rim, scratch)
                out = self._aplicar_delta_grayscale(out, dark, -float(self.rng.uniform(12, 32) * mult))
                out = self._aplicar_delta_grayscale(out, rim, float(self.rng.uniform(3, 9) * mult))
        elif tipo in {"deformacao", "amassado", "micro_entalhe"}:
            dent = np.zeros((h, w), dtype=np.uint8)
            x, y = ponto_material()
            rx = int(self.rng.integers(8, max(9, w // 7)) * mult)
            ry = int(self.rng.integers(5, max(7, h // 10)) * mult)
            cv2.ellipse(dent, (x, y), (rx, ry), float(self.rng.uniform(0, 180)), 0, 360, 255, -1, cv2.LINE_AA)
            dent = cv2.bitwise_and(cv2.GaussianBlur(dent, (7, 7), 0), material)
            out = self._aplicar_delta_grayscale(out, dent, -float(self.rng.uniform(14, 34) * mult))
            edge = cv2.Canny(dent, 40, 120)
            out = self._aplicar_delta_grayscale(out, edge, float(self.rng.uniform(3, 10) * mult))
        elif tipo == "desgaste_borda":
            edge_zone = cv2.subtract(material, cv2.erode(material, np.ones((7, 7), np.uint8), iterations=1))
            edge_pts = np.column_stack(np.where(edge_zone > 0))
            if edge_pts.size:
                wear = np.zeros((h, w), dtype=np.uint8)
                for _ in range(int(self.rng.integers(2, 5))):
                    yy, xx = edge_pts[int(self.rng.integers(0, len(edge_pts)))]
                    rx = int(self.rng.integers(5, 14) * mult)
                    ry = int(self.rng.integers(3, 10) * mult)
                    cv2.ellipse(wear, (int(xx), int(yy)), (rx, ry), float(self.rng.uniform(0, 180)), 0, 360, 255, -1, cv2.LINE_AA)
                wear = cv2.bitwise_and(cv2.GaussianBlur(wear, (5, 5), 0), material)
                out = self._aplicar_delta_grayscale(out, wear, -float(self.rng.uniform(16, 38) * mult))
                edge = cv2.Canny(wear, 30, 100)
                out = self._aplicar_delta_grayscale(out, edge, float(self.rng.uniform(4, 12) * mult))
        elif tipo in {"sulco_borda", "pitting"}:
            edge_zone = cv2.subtract(material, cv2.erode(material, np.ones((9, 9), np.uint8), iterations=1))
            source = edge_zone if tipo == "sulco_borda" else material
            source_pts = np.column_stack(np.where(source > 0))
            if source_pts.size:
                defect = np.zeros((h, w), dtype=np.uint8)
                qtd = int(self.rng.integers(4, 10)) if tipo == "pitting" else int(self.rng.integers(2, 5))
                for _ in range(qtd):
                    yy, xx = source_pts[int(self.rng.integers(0, len(source_pts)))]
                    rx = int(self.rng.integers(2, 7) * mult)
                    ry = int(self.rng.integers(2, 6) * mult)
                    cv2.ellipse(defect, (int(xx), int(yy)), (rx, ry), float(self.rng.uniform(0, 180)), 0, 360, 255, -1, cv2.LINE_AA)
                defect = cv2.bitwise_and(cv2.GaussianBlur(defect, (5, 5), 0), material)
                out = self._aplicar_delta_grayscale(out, defect, -float(self.rng.uniform(8, 24) * mult))
        elif tipo in {"opacidade_local", "mancha", "contaminacao", "desconhecido"}:
            blob = np.zeros((h, w), dtype=np.uint8)
            for _ in range(int(self.rng.integers(1, 4))):
                x, y = ponto_material()
                r = int(self.rng.integers(7, 22) * mult)
                cv2.circle(blob, (x, y), r, 255, -1, cv2.LINE_AA)
            blob = cv2.bitwise_and(cv2.GaussianBlur(blob, (9, 9), 0), material)
            delta = -float(self.rng.uniform(7, 22) * mult) if tipo != "opacidade_local" else float(self.rng.uniform(-10, 10) * mult)
            out = self._aplicar_delta_grayscale(out, blob, delta)
            stain_noise = self.rng.normal(0, 1.8 * mult, out.shape[:2]).astype(np.float32)
            for c in range(3):
                chan = out[:, :, c].astype(np.float32)
                chan[blob > 0] = np.clip(chan[blob > 0] + stain_noise[blob > 0], 0, 255)
                out[:, :, c] = chan.astype(np.uint8)
        return out

    def _aplicar_delta_grayscale(self, img, mask, delta: float):
        if mask.ndim == 3:
            mask = cv2.cvtColor(mask, cv2.COLOR_BGR2GRAY)
        alpha = (mask.astype(np.float32) / 255.0)[:, :, None]
        out = img.astype(np.float32) + alpha * delta
        return np.clip(out, 0, 255).astype(np.uint8)

    def _mascara_material(self, img):
        """Retorna máscara apenas do material da peça, excluindo fundo e furo."""
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        blur = cv2.GaussianBlur(gray, (5, 5), 0)
        _, m = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        if np.mean(m > 0) > 0.55:
            m = cv2.bitwise_not(m)
        contornos, hierarquia = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
        if not contornos:
            return m
        areas = [cv2.contourArea(c) for c in contornos]
        idx = int(np.argmax(areas))
        material = np.zeros_like(m)
        cv2.drawContours(material, contornos, idx, 255, -1)
        if hierarquia is not None:
            for i, hi in enumerate(hierarquia[0]):
                if int(hi[3]) == idx and cv2.contourArea(contornos[i]) > max(areas[idx] * 0.006, 16):
                    cv2.drawContours(material, contornos, i, 0, -1)
        material = cv2.morphologyEx(material, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8), iterations=1)
        return material

    def _score_visibilidade_defeito(self, original, alterada) -> float:
        """Estima se o defeito sintético ficou visível sobre o material.

        O score não classifica a peça em produção. Ele só evita que o catálogo
        sintético salve defeitos praticamente invisíveis, que tornam o gabarito
        injusto para o treinamento e para o relatório.
        """
        try:
            material = self._mascara_material(original) > 0
            if np.count_nonzero(material) < 64:
                return 0.0
            g0 = cv2.cvtColor(original, cv2.COLOR_BGR2GRAY).astype(np.float32)
            g1 = cv2.cvtColor(alterada, cv2.COLOR_BGR2GRAY).astype(np.float32)
            diff = np.abs(g1 - g0)[material]
            if diff.size == 0:
                return 0.0
            p95 = float(np.percentile(diff, 95)) / 255.0
            area = float(np.mean(diff > 6.0))
            return min(1.0, p95 * 0.75 + area * 2.20)
        except Exception:
            return 0.0

    def _massa(self, classe):
        if classe == "conforme" or self.rng.random() > 0.55:
            return float(self.rng.normal(12.0, 0.16))
        return float(12.0 + (-1 if self.rng.random() < 0.5 else 1) * self.rng.uniform(0.85, 1.85))

    def _extrair_arquivo(self, arquivo: Path, destino: Path):
        suf = "".join(arquivo.suffixes).lower()
        if arquivo.suffix.lower() == ".zip":
            zipfile.ZipFile(arquivo).extractall(destino)
        elif suf.endswith((".tar", ".tar.gz", ".tgz", ".tar.xz")):
            tarfile.open(arquivo).extractall(destino)
        else:
            raise ValueError(f"Formato não suportado: {arquivo}")

    def _encontrar_categoria(self, raiz: Path, categoria: str):
        for p in Path(raiz).rglob(categoria):
            if p.is_dir() and (p / "train").exists() and (p / "test").exists():
                return p
        if Path(raiz).name == categoria and (Path(raiz) / "train").exists():
            return Path(raiz)
        raise FileNotFoundError(f"Categoria {categoria!r} não encontrada em {raiz}")

    def _iterar_imagens(self, raiz: Path):
        for a in sorted(Path(raiz).rglob("*")):
            if a.is_file() and a.suffix.lower() in EXTENSOES_IMAGEM:
                yield a

    @staticmethod
    def _normalizar_tipo(nome):
        nome = (nome or "").lower()
        if nome in {"good", "conforme", "nenhum"}:
            return "nenhum"
        if "curv" in nome:
            return "risco_curvo"
        if "arranh" in nome or "hairline" in nome:
            return "arranho_fino"
        if "scratch" in nome or "risco" in nome:
            return "risco"
        if "dent" in nome or "bent" in nome or "amass" in nome:
            return "amassado"
        if "notch" in nome or "entalhe" in nome:
            return "micro_entalhe"
        if "sulco" in nome:
            return "sulco_borda"
        if "pitting" in nome or "pit" in nome:
            return "pitting"
        if "opacidade" in nome or "opaco" in nome:
            return "opacidade_local"
        if "desgaste" in nome or "borda" in nome or "lasca" in nome:
            return "desgaste_borda"
        if "color" in nome or "mancha" in nome:
            return "mancha"
        if "contamin" in nome:
            return "contaminacao"
        if "deform" in nome:
            return "deformacao"
        return "desconhecido"
