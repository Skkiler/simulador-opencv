"""Repositório MVTec ou catálogo com manifest.csv."""
from __future__ import annotations
import csv
from pathlib import Path
from typing import List
from src.domain.entities import AmostraPeca
from src.domain.enums import ClasseReal, TipoDefeito
from src.interfaces.repositories import RepositorioAmostras


class MVTecRepository(RepositorioAmostras):
    extensoes = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff"}
    def __init__(self, raiz_categoria: Path): self.raiz_categoria = Path(raiz_categoria)

    def listar_amostras(self, limite: int | None = None) -> List[AmostraPeca]:
        if not self.raiz_categoria.exists(): raise FileNotFoundError(f"Pasta da categoria não encontrada: {self.raiz_categoria}")
        manifest = self.raiz_categoria / "manifest.csv"
        if manifest.exists(): return self._listar_manifest(manifest, limite)
        amostras=[]
        for subset in ("train","test"):
            raiz = self.raiz_categoria/subset
            if not raiz.exists(): continue
            for pasta in sorted(p for p in raiz.iterdir() if p.is_dir()):
                nome = pasta.name.lower(); nome_base = nome[:-4] if nome.endswith("_aug") else nome
                classe = ClasseReal.CONFORME if nome_base == "good" else ClasseReal.NAO_CONFORME
                tipo = self._mapear_tipo_defeito(nome_base)
                for img in sorted(pasta.iterdir()):
                    if img.suffix.lower() not in self.extensoes: continue
                    amostras.append(AmostraPeca(f"{subset}_{nome}_{img.stem}", img, classe, tipo, f"{subset}/{nome}", None, 0.18 if classe==ClasseReal.CONFORME else 0.55, "real_mvtec"))
        amostras = sorted(amostras, key=lambda a:(a.origem,a.id_peca))
        return amostras[:limite] if limite else amostras

<<<<<<< HEAD
    def _listar_manifest(self, manifest: Path, limite: int | None) -> list[AmostraPeca]:
        out=[]
        with manifest.open(newline='', encoding='utf-8') as f:
            for row in csv.DictReader(f):
                img = Path(row.get('caminho_imagem',''))
                if not img.is_absolute(): img = manifest.parent / img
                classe = ClasseReal.CONFORME if row.get('classe_esperada') == 'conforme' else ClasseReal.NAO_CONFORME
                massa = row.get('massa_simulada_g')
                out.append(AmostraPeca(
                    row.get('id_peca') or img.stem, img, classe, self._mapear_tipo_defeito(row.get('tipo_defeito','')),
                    row.get('origem','manifest'), float(massa) if massa not in (None,'') else None,
                    float(row.get('dificuldade_visual',0) or 0), row.get('status_catalogo','catalogo')
                ))
        return out[:limite] if limite else out
=======
        amostras: List[AmostraPeca] = []
        for subconjunto in ("train", "test"):
            raiz_sub = self.raiz_categoria / subconjunto
            if not raiz_sub.exists():
                continue
            for pasta_classe in sorted(p for p in raiz_sub.iterdir() if p.is_dir()):
                nome_classe = pasta_classe.name.lower()
                nome_base = nome_classe[:-4] if nome_classe.endswith("_aug") else nome_classe
                classe = ClasseReal.CONFORME if nome_base == "good" else ClasseReal.NAO_CONFORME
                tipo = self._mapear_tipo_defeito(nome_base)
                for img in sorted(pasta_classe.iterdir()):
                    if img.suffix.lower() not in self.extensoes:
                        continue
                    amostras.append(
                        AmostraPeca(
                            id_peca=f"{subconjunto}_{nome_classe}_{img.stem}",
                            caminho_imagem=img,
                            classe_esperada=classe,
                            tipo_defeito=tipo,
                            origem=f"{subconjunto}/{nome_classe}",
                        )
                    )

        # Ordenação estável: primeiro bons de treino, depois teste. Isso ajuda na calibração.
        amostras = sorted(amostras, key=lambda a: (a.origem, a.id_peca))
        if limite is not None:
            return amostras[:limite]
        return amostras
>>>>>>> 5b469796278c0b3b1eee7c98c36312681a6dd212

    @staticmethod
    def _mapear_tipo_defeito(nome: str) -> TipoDefeito:
        nome = (nome or '').lower()
        if nome in {'good','bom','conforme','nenhum'}: return TipoDefeito.NENHUM
        if 'scratch' in nome or 'risco' in nome: return TipoDefeito.RISCO
        if 'bent' in nome or 'dent' in nome or 'amass' in nome: return TipoDefeito.AMASSADO
        if 'color' in nome or 'mancha' in nome: return TipoDefeito.MANCHA
        if 'contamin' in nome: return TipoDefeito.CONTAMINACAO
        if 'deform' in nome: return TipoDefeito.DEFORMACAO
        return TipoDefeito.DESCONHECIDO
