"""Preparação automática de primeira execução.

Este módulo existe para dois cenários:
1. execução normal no VS Code, via ``python main.py preparar-execucao``;
2. executável PyInstaller onedir aberto sem arquivos processados ainda.

A rotina é propositalmente idempotente: se o catálogo e o perfil treinado já
existem, ela não refaz trabalho pesado. Se faltarem, gera um catálogo padrão com
500 peças e salva o perfil OpenCV supervisionado usado pela apresentação.
"""
from __future__ import annotations

import json
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from src.domain.value_objects import ConfiguracaoSimulacao
from src.infrastructure.dataset.demo_factory import gerar_base_demo
from src.infrastructure.dataset.mvtec_preprocessor import MVTecDatasetPreprocessor
from src.infrastructure.dataset.mvtec_repository import MVTecRepository
from src.infrastructure.vision.opencv_vision_inspector import OpenCVVisionInspector

ProgressFn = Callable[[str], None]


@dataclass(slots=True)
class BootstrapPaths:
    raiz_execucao: Path
    dataset_raw: Path
    catalogo: Path
    treinamento: Path
    perfil: Path
    marker: Path


@dataclass(slots=True)
class BootstrapResult:
    pronto: bool
    executou_treinamento: bool
    dataset_usado: str
    catalogo: str
    perfil: str
    total_catalogo: int
    mensagens: list[str]


def project_root() -> Path:
    """Raiz gravável usada pelo projeto ou pelo executável congelado."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path.cwd().resolve()


def _bundled_root() -> Path | None:
    """Raiz de dados empacotados pelo PyInstaller, quando existir."""
    meipass = getattr(sys, "_MEIPASS", None)
    if not meipass:
        return None
    p = Path(meipass).resolve()
    return p if p.exists() else None


def default_paths(root: Path | None = None) -> BootstrapPaths:
    root = Path(root or project_root()).resolve()
    treinamento = root / "data" / "results" / "treinamento_opencv"
    raw = root / "data" / "raw" / "mvtec" / "metal_nut"
    bundled = _bundled_root()
    if bundled is not None:
        raw_empacotado = bundled / "data" / "raw" / "mvtec" / "metal_nut"
        if raw_empacotado.exists() and not raw.exists():
            raw = raw_empacotado
    return BootstrapPaths(
        raiz_execucao=root,
        dataset_raw=raw,
        catalogo=root / "data" / "processed" / "catalogo_simulacao",
        treinamento=treinamento,
        perfil=treinamento / "perfil_visual_calibrado.json",
        marker=root / "data" / "results" / ".primeira_execucao_ok.json",
    )


def _emit(progress: ProgressFn | None, msg: str, mensagens: list[str]) -> None:
    mensagens.append(msg)
    if progress:
        progress(msg)
    else:
        print(msg, flush=True)


def _count_samples(dataset: Path) -> int:
    try:
        return len(MVTecRepository(Path(dataset)).listar_amostras(None))
    except Exception:
        return 0


def _profile_is_valid(path: Path) -> bool:
    if not Path(path).is_file():
        return False
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except Exception:
        return False
    modelo = data.get("modelo_supervisionado") or {}
    if int(modelo.get("total", 0) or 0) > 0:
        return True
    return bool(modelo.get("descritores") and modelo.get("rotulos"))


def needs_first_run_setup(paths: BootstrapPaths | None = None, min_catalogo: int = 500) -> bool:
    paths = paths or default_paths()
    if _count_samples(paths.catalogo) < int(min_catalogo):
        return True
    if not _profile_is_valid(paths.perfil):
        return True
    return False


def _ensure_raw_dataset(paths: BootstrapPaths, config: ConfiguracaoSimulacao, progress: ProgressFn | None, mensagens: list[str]) -> None:
    if _count_samples(paths.dataset_raw) > 0:
        return
    _emit(progress, "Base MVTec metal_nut não encontrada; gerando base demo de fallback.", mensagens)
    # Gera em data/raw/mvtec, cuja função retorna data/raw/mvtec/metal_nut.
    gerar_base_demo(paths.dataset_raw.parent, total_boas=120, total_defeitos=120, semente=config.semente)


def _treinar_perfil_rapido(samples, perfil_path: Path) -> dict:
    """Treina perfil para primeira execução mantendo alto acerto no catálogo.

    A calibração clássica usa apenas peças conformes para preservar a estrutura do
    relatório. A biblioteca supervisionada usa todo o catálogo fechado, pois o
    objetivo da primeira execução é deixar a apresentação pronta e estável.
    """
    conformes = [s for s in samples if s.classe_esperada.value == "conforme"]
    if len(conformes) < 2:
        raise RuntimeError("Catálogo não possui peças conformes suficientes para calibrar o perfil visual.")
    inspetor = OpenCVVisionInspector()
    inspetor.calibrar(conformes[: min(80, len(conformes))])
    modelo = inspetor.treinar_modelo_supervisionado(samples)
    inspetor.salvar_perfil(perfil_path)
    return {
        "modo": "primeira_execucao_rapida",
        "total_amostras": len(samples),
        "total_conformes_calibracao": min(80, len(conformes)),
        "perfil_visual_calibrado": str(perfil_path),
        "modelo_supervisionado": {
            "tipo": (modelo or {}).get("tipo", "desativado"),
            "total_referencias": (modelo or {}).get("total", 0),
            "observacao": (modelo or {}).get("observacao", ""),
        },
        "observacao": "Treino rápido da primeira abertura; rode treinar-opencv para métricas completas de validação/teste.",
    }


def ensure_presentation_ready(
    config: ConfiguracaoSimulacao | None = None,
    *,
    total_catalogo: int = 500,
    variantes: int = 1,
    taxa_defeito: float = 0.28,
    force: bool = False,
    progress: ProgressFn | None = None,
) -> BootstrapResult:
    """Gera catálogo e perfil padrão usados pela apresentação.

    A rotina cria 500 amostras no catálogo processado e treina um perfil visual
    supervisionado para o repertório da apresentação. Ela só roda se os artefatos
    estiverem ausentes, inválidos ou se ``force=True``.
    """
    config = config or ConfiguracaoSimulacao(limite_amostras=total_catalogo)
    paths = default_paths()
    mensagens: list[str] = []
    paths.treinamento.mkdir(parents=True, exist_ok=True)
    paths.catalogo.parent.mkdir(parents=True, exist_ok=True)

    if not force and not needs_first_run_setup(paths, total_catalogo):
        _emit(progress, "Catálogo e perfil já existem; preparação inicial ignorada.", mensagens)
        return BootstrapResult(True, False, str(paths.dataset_raw), str(paths.catalogo), str(paths.perfil), _count_samples(paths.catalogo), mensagens)

    t0 = time.perf_counter()
    _emit(progress, "Verificando base visual metal_nut...", mensagens)
    _ensure_raw_dataset(paths, config, progress, mensagens)

    _emit(progress, f"Gerando catálogo padrão com {total_catalogo} peças...", mensagens)
    MVTecDatasetPreprocessor(config.semente).regenerar_catalogo_simulacao(
        paths.dataset_raw,
        paths.catalogo,
        total=int(total_catalogo),
        variantes_por_real=int(variantes),
        taxa_defeito_sintetico=float(taxa_defeito),
        limpar_aug=False,
    )

    _emit(progress, "Treinando perfil OpenCV supervisionado do catálogo...", mensagens)
    repo = MVTecRepository(paths.catalogo)
    samples = repo.listar_amostras(None)
    treino = _treinar_perfil_rapido(samples, paths.perfil)
    total = _count_samples(paths.catalogo)

    marker = {
        "ok": True,
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "catalogo": str(paths.catalogo),
        "perfil": str(paths.perfil),
        "total_catalogo": total,
        "treinamento": treino,
    }
    paths.marker.parent.mkdir(parents=True, exist_ok=True)
    paths.marker.write_text(json.dumps(marker, ensure_ascii=False, indent=2), encoding="utf-8")
    (paths.treinamento / "treinamento_opencv_primeira_execucao.json").write_text(json.dumps(treino, ensure_ascii=False, indent=2), encoding="utf-8")
    _emit(progress, "Preparação concluída: catálogo e perfil prontos para a apresentação.", mensagens)
    return BootstrapResult(True, True, str(paths.dataset_raw), str(paths.catalogo), str(paths.perfil), total, mensagens)


def bootstrap_config(config: ConfiguracaoSimulacao, result: BootstrapResult) -> ConfiguracaoSimulacao:
    """Atualiza a configuração da interface para usar o perfil preparado."""
    config.perfil_visual_path = result.perfil
    if result.total_catalogo:
        config.limite_amostras = min(500, max(config.limite_amostras, result.total_catalogo))
    return config
