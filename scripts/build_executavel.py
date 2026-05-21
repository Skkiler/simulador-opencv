"""Build local do executável do simulador.

Exemplos:
    python scripts/build_executavel.py --modo pyinstaller
    python scripts/build_executavel.py --modo pyside6-deploy
    python scripts/build_executavel.py --icone assets/icon.ico
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path


def _run(cmd: list[str]) -> None:
    print("Executando:", " ".join(cmd))
    subprocess.check_call(cmd)


def _build_pyinstaller(name: str, icon: Path | None, onefile: bool) -> None:
    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconsole",
        "--name",
        name,
        "--clean",
    ]
    if onefile:
        cmd.append("--onefile")
    if icon and icon.exists():
        cmd.extend(["--icon", str(icon)])
    cmd.append("main.py")
    _run(cmd)


def _build_pyside6_deploy(main_file: Path) -> None:
    exe = shutil.which("pyside6-deploy") or shutil.which("pyside6-deploy.exe")
    if not exe:
        raise RuntimeError("pyside6-deploy não encontrado. Instale PySide6 e use o ambiente virtual do projeto.")
    _run([exe, str(main_file)])


def main() -> None:
    parser = argparse.ArgumentParser(description="Build do executável do simulador A3.")
    parser.add_argument("--modo", choices=["pyinstaller", "pyside6-deploy"], default="pyinstaller")
    parser.add_argument("--nome", default="A3_Inspecao_OpenCV")
    parser.add_argument("--icone", default="")
    parser.add_argument("--onefile", action="store_true", help="gera executável único com PyInstaller")
    args = parser.parse_args()

    icon = Path(args.icone) if args.icone else None
    if args.modo == "pyinstaller":
        _build_pyinstaller(args.nome, icon, args.onefile)
    else:
        _build_pyside6_deploy(Path("main.py"))


if __name__ == "__main__":
    main()
