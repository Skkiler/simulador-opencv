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
                    amostras.append(
                        AmostraPeca(
                            f"{subset}_{nome}_{img.stem}",
                            img,
                            classe,
                            tipo,
                            f"{subset}/{nome}",
                            None,
                            0.18 if classe == ClasseReal.CONFORME else 0.55,
                            "real_mvtec",
                            {},
                        )
                    )
        amostras = sorted(amostras, key=lambda a:(a.origem,a.id_peca))
        return amostras[:limite] if limite else amostras

    def _listar_manifest(self, manifest: Path, limite: int | None) -> list[AmostraPeca]:
        out=[]
        with manifest.open(newline='', encoding='utf-8') as f:
            for row in csv.DictReader(f):
                img = Path(row.get('caminho_imagem',''))
                if not img.is_absolute(): img = manifest.parent / img
                if not img.exists():
                    continue
                classe = ClasseReal.CONFORME if row.get('classe_esperada') == 'conforme' else ClasseReal.NAO_CONFORME
                massa = row.get('massa_simulada_g')
                metadata = {
                    k: v
                    for k, v in row.items()
                    if k
                    not in {
                        "id_peca",
                        "caminho_imagem",
                        "classe_esperada",
                        "tipo_defeito",
                        "origem",
                        "origem_real",
                        "massa_simulada_g",
                        "dificuldade_visual",
                        "status_catalogo",
                    }
                }
                metadata.setdefault("origem_real", row.get("origem_real") or row.get("origem", "manifest"))
                out.append(
                    AmostraPeca(
                        row.get("id_peca") or img.stem,
                        img,
                        classe,
                        self._mapear_tipo_defeito(row.get("tipo_defeito", "")),
                        row.get("origem_real") or row.get("origem", "manifest"),
                        float(massa) if massa not in (None, "") else None,
                        float(row.get("dificuldade_visual", 0) or 0),
                        row.get("status_catalogo", "catalogo"),
                        metadata,
                    )
                )
        return out[:limite] if limite else out

    @staticmethod
    def _mapear_tipo_defeito(nome: str) -> TipoDefeito:
        nome = (nome or '').lower()
        if nome in {'good','bom','conforme','nenhum'}: return TipoDefeito.NENHUM
        if any(t in nome for t in ['scratch', 'risco', 'arranho', 'sulco', 'pitting', 'micro_entalhe']): return TipoDefeito.RISCO
        if any(t in nome for t in ['bent', 'dent', 'amass', 'desgaste_borda']): return TipoDefeito.AMASSADO
        if any(t in nome for t in ['color', 'mancha', 'opacidade']): return TipoDefeito.MANCHA
        if 'contamin' in nome: return TipoDefeito.CONTAMINACAO
        if 'deform' in nome: return TipoDefeito.DEFORMACAO
        return TipoDefeito.DESCONHECIDO
