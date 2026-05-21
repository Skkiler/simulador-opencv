from pathlib import Path
from src.infrastructure.dataset.demo_factory import gerar_base_demo

if __name__ == "__main__":
    print(gerar_base_demo(Path("data/raw/mvtec")))
