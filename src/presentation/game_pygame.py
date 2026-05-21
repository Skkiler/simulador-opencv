"""Compatibilidade temporária para o antigo ponto de entrada `game_pygame`.

A interface principal foi migrada para Qt/PySide6 para melhorar fullscreen,
renderização de textos e visualização Ladder. Este módulo permanece apenas para
não quebrar imports antigos.
"""
from __future__ import annotations

from pathlib import Path

from src.domain.value_objects import ConfiguracaoSimulacao
from src.presentation.qt_industrial_simulator import iniciar_interface_qt


def iniciar_interface_game(caminho_dataset: Path, config: ConfiguracaoSimulacao) -> None:
    iniciar_interface_qt(caminho_dataset, config)
