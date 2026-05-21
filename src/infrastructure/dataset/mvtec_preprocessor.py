<<<<<<< HEAD
"""Preparação de imagens reais, catálogo e aumento realista."""
from __future__ import annotations
import csv, shutil, tarfile, zipfile
from dataclasses import dataclass
from pathlib import Path
import numpy as np
=======
"""Preparação, extração e aumento de imagens no padrão MVTec AD.

Este módulo centraliza tarefas de alimentação do dataset. Ele não faz inspeção;
sua responsabilidade é preparar imagens para que o pipeline OpenCV receba dados
mais variados, organizados e robustos.
"""
from __future__ import annotations

import csv
import shutil
import tarfile
import zipfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np

>>>>>>> 5b469796278c0b3b1eee7c98c36312681a6dd212
try:
    import cv2
except Exception:  # pragma: no cover
    cv2 = None
<<<<<<< HEAD
EXTENSOES_IMAGEM = {'.png','.jpg','.jpeg','.bmp','.tif','.tiff'}

@dataclass(slots=True)
class ResultadoPreparacaoDataset:
=======


EXTENSOES_IMAGEM = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff"}


@dataclass(slots=True)
class ResultadoPreparacaoDataset:
    """Resumo da preparação de imagens."""

>>>>>>> 5b469796278c0b3b1eee7c98c36312681a6dd212
    destino: Path
    arquivos_processados: int
    arquivos_gerados: int
    observacao: str

<<<<<<< HEAD
class MVTecDatasetPreprocessor:
    def __init__(self, semente:int=42):
        if cv2 is None: raise RuntimeError('OpenCV não está instalado. Instale com: pip install opencv-python')
        self.rng = np.random.default_rng(semente)

    def preparar_categoria(self, origem: Path, destino: Path, categoria: str='metal_nut') -> ResultadoPreparacaoDataset:
        origem=Path(origem); destino=Path(destino); destino.mkdir(parents=True, exist_ok=True)
        tmp=destino/'_tmp_extraido'; shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir(parents=True, exist_ok=True)
        busca=origem
        if origem.is_file(): self._extrair_arquivo(origem,tmp); busca=tmp
        cat=self._encontrar_categoria(busca,categoria); dest=destino/categoria
        shutil.rmtree(dest, ignore_errors=True); shutil.copytree(cat,dest); shutil.rmtree(tmp, ignore_errors=True)
        return ResultadoPreparacaoDataset(dest, len(list(self._iterar_imagens(dest))), 0, 'categoria preparada')

    def criar_catalogo_simulacao(self, raiz_categoria: Path, destino: Path, total:int=120, variantes_por_real:int=1, taxa_defeito_sintetico:float=0.28) -> ResultadoPreparacaoDataset:
        raiz_categoria=Path(raiz_categoria); destino=Path(destino); img_dir=destino/'imagens'
        shutil.rmtree(destino, ignore_errors=True); img_dir.mkdir(parents=True, exist_ok=True)
        fontes=self._coletar_fontes(raiz_categoria)
        if not fontes: raise FileNotFoundError(f'Nenhuma imagem encontrada em {raiz_categoria}')
        self.rng.shuffle(fontes); rows=[]; i=0
        while len(rows) < total:
            origem, classe, tipo = fontes[i % len(fontes)]; i += 1
            img=cv2.imread(str(origem));
            if img is None: continue
            out=img.copy(); classe_final=classe; tipo_final=tipo; status='real_mvtec'; dif=0.16 if classe=='conforme' else 0.58
            if variantes_por_real>0 or self.rng.random()<0.55:
                out=self._variar_imagem_realista(out, tipo, 'medio')
                status='real_variada'
            if classe=='conforme' and self.rng.random()<taxa_defeito_sintetico:
                tipo_final=str(self.rng.choice(['risco','deformacao','mancha']))
                out=self._aplicar_defeito_sintetico(out, tipo_final, 'medio')
                classe_final='nao_conforme'; status='sintetica_defeito'; dif=float(self.rng.uniform(.48,.85))
            nome=f"peca_{len(rows)+1:04d}_{classe_final}_{tipo_final}.png"; rel=Path('imagens')/nome
            cv2.imwrite(str(destino/rel), out); massa=self._massa(classe_final)
            rows.append({'id_peca':f"P{len(rows)+1:04d}", 'caminho_imagem':str(rel).replace('\\','/'), 'classe_esperada':classe_final, 'tipo_defeito':tipo_final, 'massa_simulada_g':f'{massa:.3f}', 'dificuldade_visual':f'{dif:.3f}', 'status_catalogo':status, 'origem':str(origem).replace('\\','/')})
        with (destino/'manifest.csv').open('w', newline='', encoding='utf-8') as f:
            wr=csv.DictWriter(f, fieldnames=list(rows[0].keys())); wr.writeheader(); wr.writerows(rows)
        return ResultadoPreparacaoDataset(destino, len(fontes), len(rows), 'catálogo de simulação criado')

    def aumentar_categoria(self, raiz_categoria: Path, variantes_por_imagem:int=2, incluir_treino:bool=False, intensidade:str='medio') -> ResultadoPreparacaoDataset:
        raiz_categoria=Path(raiz_categoria); fontes=[]
        for subset in ['test'] + (['train'] if incluir_treino else []):
            raiz=raiz_categoria/subset
            if raiz.exists():
                for pasta in sorted(p for p in raiz.iterdir() if p.is_dir() and not p.name.endswith('_aug')): fontes.extend(self._iterar_imagens(pasta))
        ger=0
        for imagem in fontes:
            img=cv2.imread(str(imagem));
            if img is None: continue
            dest=imagem.parent.parent/f'{imagem.parent.name}_aug'; dest.mkdir(parents=True, exist_ok=True)
            for i in range(max(1,variantes_por_imagem)):
                aug=self._variar_imagem_realista(img, imagem.parent.name, intensidade)
                if imagem.parent.name != 'good' and self.rng.random()<0.55: aug=self._aplicar_defeito_sintetico(aug, self._normalizar_tipo(imagem.parent.name), intensidade)
                cv2.imwrite(str(dest/f'{imagem.stem}_aug_{i:02d}{imagem.suffix}'), aug); ger+=1
        return ResultadoPreparacaoDataset(raiz_categoria, len(fontes), ger, 'aumento realista concluído')

    def _coletar_fontes(self, raiz: Path):
        out=[]
        for subset in ('test','train'):
            rs=raiz/subset
            if not rs.exists(): continue
            for pasta in sorted(p for p in rs.iterdir() if p.is_dir() and not p.name.endswith('_aug')):
                classe='conforme' if pasta.name=='good' else 'nao_conforme'; tipo=self._normalizar_tipo(pasta.name)
                for img in self._iterar_imagens(pasta): out.append((img,classe,tipo))
        return out

    def _variar_imagem_realista(self, img, tipo='good', intensidade='medio'):
        h,w=img.shape[:2]; mult={'leve':.65,'medio':1.0,'forte':1.35}.get(intensidade,1.0); out=img.copy()
        margem=int(4*mult); src=np.float32([[0,0],[w-1,0],[0,h-1],[w-1,h-1]]); dst=src+self.rng.uniform(-margem,margem,src.shape).astype(np.float32)
        out=cv2.warpPerspective(out, cv2.getPerspectiveTransform(src,dst), (w,h), borderMode=cv2.BORDER_REFLECT)
        mat=cv2.getRotationMatrix2D((w/2,h/2), float(self.rng.uniform(-5,5)*mult), float(self.rng.uniform(.97,1.03)))
        mat[0,2]+=float(self.rng.uniform(-3,3)*mult); mat[1,2]+=float(self.rng.uniform(-3,3)*mult)
        out=cv2.warpAffine(out, mat, (w,h), borderMode=cv2.BORDER_REFLECT)
        if self.rng.random()<.45:
            f=float(self.rng.uniform(.60,.90)); small=cv2.resize(out,(max(12,int(w*f)),max(12,int(h*f))),interpolation=cv2.INTER_AREA); out=cv2.resize(small,(w,h),interpolation=cv2.INTER_LINEAR)
        if self.rng.random()<.40: out=cv2.GaussianBlur(out, (3 if self.rng.random()<.8 else 5,)*2, 0)
        noise=self.rng.normal(0,float(self.rng.uniform(1.5,5.5)*mult),out.shape).astype(np.int16); out=np.clip(out.astype(np.int16)+noise,0,255).astype(np.uint8)
        return np.clip(out.astype(np.float32)*float(self.rng.uniform(.92,1.08))+float(self.rng.uniform(-8,8)*mult),0,255).astype(np.uint8)

    def _aplicar_defeito_sintetico(self, img, tipo, intensidade='medio'):
        out=img.copy(); h,w=out.shape[:2]; mask=self._mascara_material(out); pts=np.column_stack(np.where(mask>0))
        if pts.size == 0: return out
        mult={'leve':.65,'medio':1.0,'forte':1.35}.get(intensidade,1.0)
        def ponto_material():
            y,x=pts[int(self.rng.integers(0,len(pts)))]; return int(x),int(y)
        if tipo=='risco':
            for _ in range(int(self.rng.integers(1,3))):
                x1,y1=ponto_material(); x2,y2=ponto_material(); cor=int(self.rng.integers(45,230)); esp=max(1,int(self.rng.integers(1,3)*mult)); cv2.line(out,(x1,y1),(x2,y2),(cor,cor,cor),esp,cv2.LINE_AA)
        elif tipo in {'deformacao','amassado'}:
            overlay=out.copy(); x,y=ponto_material(); rx=int(self.rng.integers(8,max(9,w//8))*mult); ry=int(self.rng.integers(6,max(7,h//10))*mult); cv2.ellipse(overlay,(x,y),(rx,ry),float(self.rng.uniform(0,180)),0,360,(35,35,35),-1,cv2.LINE_AA); out=cv2.addWeighted(overlay,.24,out,.76,0)
        elif tipo in {'mancha','contaminacao'}:
            overlay=out.copy()
            for _ in range(int(self.rng.integers(1,4))):
                x,y=ponto_material(); r=int(self.rng.integers(6,18)*mult); cor=int(self.rng.integers(20,90)); cv2.circle(overlay,(x,y),r,(cor,cor,cor),-1,cv2.LINE_AA)
            out=cv2.addWeighted(overlay,.32,out,.68,0)
        return out

    def _mascara_material(self, img):
        gray=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY); blur=cv2.GaussianBlur(gray,(5,5),0); _,m=cv2.threshold(blur,0,255,cv2.THRESH_BINARY+cv2.THRESH_OTSU)
        if np.mean(m>0)>.55: m=cv2.bitwise_not(m)
        kernel=np.ones((5,5),np.uint8); m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,kernel,iterations=2)
        return m

    def _massa(self, classe):
        if classe=='conforme' or self.rng.random()>.55: return float(self.rng.normal(12.0,.16))
        return float(12.0 + (-1 if self.rng.random()<.5 else 1)*self.rng.uniform(.85,1.85))

    def _extrair_arquivo(self, arquivo: Path, destino: Path):
        suf=''.join(arquivo.suffixes).lower()
        if arquivo.suffix.lower()=='.zip': zipfile.ZipFile(arquivo).extractall(destino)
        elif suf.endswith(('.tar','.tar.gz','.tgz','.tar.xz')): tarfile.open(arquivo).extractall(destino)
        else: raise ValueError(f'Formato não suportado: {arquivo}')
    def _encontrar_categoria(self, raiz:Path, categoria:str):
        for p in Path(raiz).rglob(categoria):
            if p.is_dir() and (p/'train').exists() and (p/'test').exists(): return p
        if Path(raiz).name==categoria and (Path(raiz)/'train').exists(): return Path(raiz)
        raise FileNotFoundError(f'Categoria {categoria!r} não encontrada em {raiz}')
    def _iterar_imagens(self, raiz:Path):
        for a in sorted(Path(raiz).rglob('*')):
            if a.is_file() and a.suffix.lower() in EXTENSOES_IMAGEM: yield a
    @staticmethod
    def _normalizar_tipo(nome):
        nome=(nome or '').lower()
        if nome in {'good','conforme','nenhum'}: return 'nenhum'
        if 'scratch' in nome or 'risco' in nome: return 'risco'
        if 'dent' in nome or 'bent' in nome or 'amass' in nome: return 'amassado'
        if 'color' in nome or 'mancha' in nome: return 'mancha'
        if 'contamin' in nome: return 'contaminacao'
        if 'deform' in nome: return 'deformacao'
        return 'desconhecido'
=======

class MVTecDatasetPreprocessor:
    """Extrai, reorganiza e aumenta imagens do MVTec AD.

    A classe é usada pela CLI para três fluxos: preparar uma categoria compactada,
    extrair amostras para treino/teste do OpenCV e gerar variações controladas das
    imagens. As variações ajudam a testar a robustez contra rotação, leve
    deformação, baixa resolução, ruído, desfoque e variação de iluminação.
    """

    def __init__(self, semente: int = 42):
        if cv2 is None:
            raise RuntimeError("OpenCV não está instalado. Instale com: pip install opencv-python")
        self.rng = np.random.default_rng(semente)

    def preparar_categoria(self, origem: Path, destino: Path, categoria: str = "metal_nut") -> ResultadoPreparacaoDataset:
        origem = Path(origem)
        destino = Path(destino)
        destino.mkdir(parents=True, exist_ok=True)
        pasta_trabalho = destino / "_tmp_extraido"
        if pasta_trabalho.exists():
            shutil.rmtree(pasta_trabalho)
        pasta_trabalho.mkdir(parents=True, exist_ok=True)

        base_busca = origem
        if origem.is_file():
            self._extrair_arquivo(origem, pasta_trabalho)
            base_busca = pasta_trabalho

        categoria_origem = self._encontrar_categoria(base_busca, categoria)
        categoria_destino = destino / categoria
        if categoria_destino.exists():
            shutil.rmtree(categoria_destino)
        shutil.copytree(categoria_origem, categoria_destino)
        arquivos = list(self._iterar_imagens(categoria_destino))

        if pasta_trabalho.exists():
            shutil.rmtree(pasta_trabalho)
        return ResultadoPreparacaoDataset(categoria_destino, len(arquivos), 0, "categoria preparada")

    def extrair_para_opencv(self, raiz_categoria: Path, destino: Path) -> ResultadoPreparacaoDataset:
        """Cria uma base processada para calibração/teste do pipeline OpenCV.

        Saída:
            destino/calibracao/good
            destino/teste/good
            destino/teste/<defeito>
            destino/manifest.csv
        """
        raiz_categoria = Path(raiz_categoria)
        destino = Path(destino)
        if not raiz_categoria.exists():
            raise FileNotFoundError(f"Categoria não encontrada: {raiz_categoria}")
        if destino.exists():
            shutil.rmtree(destino)
        destino.mkdir(parents=True, exist_ok=True)

        manifest = []
        gerados = 0
        for subconjunto, saida_base in [("train", "calibracao"), ("test", "teste")]:
            raiz_sub = raiz_categoria / subconjunto
            if not raiz_sub.exists():
                continue
            for pasta_classe in sorted(p for p in raiz_sub.iterdir() if p.is_dir() and not p.name.endswith("_aug")):
                classe = pasta_classe.name
                saida = destino / saida_base / classe
                saida.mkdir(parents=True, exist_ok=True)
                for img in self._iterar_imagens(pasta_classe):
                    novo_nome = f"{subconjunto}_{classe}_{img.name}"
                    dest_img = saida / novo_nome
                    shutil.copy2(img, dest_img)
                    manifest.append({
                        "arquivo": str(dest_img.relative_to(destino)),
                        "origem": str(img),
                        "subconjunto": subconjunto,
                        "grupo": saida_base,
                        "classe": "conforme" if classe == "good" else "nao_conforme",
                        "tipo_defeito": classe,
                    })
                    gerados += 1

        with (destino / "manifest.csv").open("w", newline="", encoding="utf-8") as f:
            campos = ["arquivo", "origem", "subconjunto", "grupo", "classe", "tipo_defeito"]
            writer = csv.DictWriter(f, fieldnames=campos)
            writer.writeheader()
            writer.writerows(manifest)
        return ResultadoPreparacaoDataset(destino, len(manifest), gerados, "extração para OpenCV concluída")

    def aumentar_categoria(
        self,
        raiz_categoria: Path,
        variantes_por_imagem: int = 2,
        incluir_treino: bool = False,
        intensidade: str = "media",
    ) -> ResultadoPreparacaoDataset:
        """Gera imagens aumentadas dentro de pastas *_aug.

        Por padrão aumenta apenas o conjunto de teste. Use incluir_treino=True se
        quiser ampliar também imagens boas de treino para calibrar um perfil mais
        tolerante. O parâmetro intensidade controla a agressividade das variações.
        """
        raiz_categoria = Path(raiz_categoria)
        if not raiz_categoria.exists():
            raise FileNotFoundError(f"Categoria não encontrada: {raiz_categoria}")
        fontes = []
        subconjuntos = ["test"] + (["train"] if incluir_treino else [])
        for subconjunto in subconjuntos:
            raiz_sub = raiz_categoria / subconjunto
            if not raiz_sub.exists():
                continue
            for pasta_classe in sorted(p for p in raiz_sub.iterdir() if p.is_dir() and not p.name.endswith("_aug")):
                fontes.extend(self._iterar_imagens(pasta_classe))

        geradas = 0
        for imagem in fontes:
            img = cv2.imread(str(imagem))
            if img is None:
                continue
            destino = imagem.parent.parent / f"{imagem.parent.name}_aug"
            destino.mkdir(parents=True, exist_ok=True)
            for i in range(max(1, variantes_por_imagem)):
                aug = self._variar_imagem(img, intensidade=intensidade)
                nome = destino / f"{imagem.stem}_aug_{i:02d}{imagem.suffix}"
                cv2.imwrite(str(nome), aug)
                geradas += 1
        return ResultadoPreparacaoDataset(raiz_categoria, len(fontes), geradas, "aumento concluído")

    def _extrair_arquivo(self, arquivo: Path, destino: Path) -> None:
        sufixos = "".join(arquivo.suffixes).lower()
        if arquivo.suffix.lower() == ".zip":
            with zipfile.ZipFile(arquivo) as zf:
                zf.extractall(destino)
        elif sufixos.endswith((".tar", ".tar.gz", ".tgz", ".tar.xz")):
            with tarfile.open(arquivo) as tf:
                tf.extractall(destino)
        else:
            raise ValueError(f"Formato de arquivo não suportado para extração: {arquivo}")

    def _encontrar_categoria(self, raiz: Path, categoria: str) -> Path:
        candidatos = [p for p in Path(raiz).rglob(categoria) if p.is_dir()]
        for candidato in candidatos:
            if (candidato / "train").exists() and (candidato / "test").exists():
                return candidato
        if Path(raiz).name == categoria and (Path(raiz) / "train").exists():
            return Path(raiz)
        raise FileNotFoundError(f"Não foi possível localizar a categoria {categoria!r} dentro de {raiz}")

    def _iterar_imagens(self, raiz: Path):
        for arquivo in sorted(Path(raiz).rglob("*")):
            if arquivo.is_file() and arquivo.suffix.lower() in EXTENSOES_IMAGEM:
                yield arquivo

    def _variar_imagem(self, img: np.ndarray, intensidade: str = "media") -> np.ndarray:
        h, w = img.shape[:2]
        escala_int = {"leve": 0.65, "media": 1.0, "forte": 1.45}.get(intensidade, 1.0)

        # Rotação, escala e translação preservam a identidade, mas testam robustez geométrica.
        angulo = float(self.rng.uniform(-7.0, 7.0) * escala_int)
        escala = float(self.rng.uniform(0.94, 1.06))
        matriz = cv2.getRotationMatrix2D((w / 2, h / 2), angulo, escala)
        matriz[0, 2] += float(self.rng.uniform(-4, 4) * escala_int)
        matriz[1, 2] += float(self.rng.uniform(-4, 4) * escala_int)
        out = cv2.warpAffine(img, matriz, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

        # Pequena deformação por cisalhamento para simular perspectiva/posicionamento imperfeito.
        if self.rng.random() < 0.45:
            cis = float(self.rng.uniform(-0.035, 0.035) * escala_int)
            mat_cis = np.float32([[1, cis, -cis * h / 2], [cis * 0.25, 1, -cis * w / 8]])
            out = cv2.warpAffine(out, mat_cis, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

        if self.rng.random() < 0.65:
            fator = float(self.rng.uniform(0.52, 0.85 if intensidade != "forte" else 0.72))
            pequena = cv2.resize(out, (max(8, int(w * fator)), max(8, int(h * fator))), interpolation=cv2.INTER_AREA)
            out = cv2.resize(pequena, (w, h), interpolation=cv2.INTER_LINEAR)

        if self.rng.random() < 0.55:
            k = 3 if intensidade != "forte" else 5
            out = cv2.GaussianBlur(out, (k, k), 0)

        ruido_sigma = float(self.rng.uniform(2, 9) * escala_int)
        ruido = self.rng.normal(0, ruido_sigma, out.shape).astype(np.int16)
        out = np.clip(out.astype(np.int16) + ruido, 0, 255).astype(np.uint8)

        alpha = float(self.rng.uniform(0.88, 1.12))
        beta = float(self.rng.uniform(-12, 12) * escala_int)
        out = np.clip(out.astype(np.float32) * alpha + beta, 0, 255).astype(np.uint8)
        return out
>>>>>>> 5b469796278c0b3b1eee7c98c36312681a6dd212
