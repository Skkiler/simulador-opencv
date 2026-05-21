from pathlib import Path

import pytest

from src.infrastructure.dataset.demo_factory import gerar_base_demo


@pytest.fixture(scope="session")
def demo_dataset(tmp_path_factory) -> Path:
    base = tmp_path_factory.mktemp("demo_data")
    return gerar_base_demo(base, total_boas=8, total_defeitos=8, semente=123)
