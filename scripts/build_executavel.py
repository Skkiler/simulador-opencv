"""Build onedir do executável do simulador A3.

Uso recomendado no Windows/VS Code:
    python scripts/build_executavel.py --modo pyinstaller --incluir-dados

O build padrão usa PyInstaller em modo onedir. O executável pode ser aberto sem
argumentos; na primeira abertura, se não houver catálogo/perfil treinado, a
interface Qt executa a preparação automática com 500 peças.
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def _run(cmd: list[str]) -> None:
    print("Executando:", " ".join(str(c) for c in cmd))
    subprocess.check_call([str(c) for c in cmd], cwd=ROOT)


def _add_data_arg(src: Path, dst: str) -> str:
    # PyInstaller usa ';' no Windows e ':' em POSIX.
    sep = ";" if os.name == "nt" else ":"
    return f"{src}{sep}{dst}"


def _build_pyinstaller(name: str, icon: Path | None, onefile: bool, console: bool, incluir_dados: bool) -> None:
    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--name",
        name,
        "--clean",
        "--noconfirm",
        "--onefile" if onefile else "--onedir",
        "--console" if console else "--noconsole",
        "--exclude-module",
        "PyQt5",
        "--exclude-module",
        "PyQt6",
        "--exclude-module",
        "PySide2",
    ]
    if icon and icon.exists():
        cmd.extend(["--icon", str(icon)])

    if incluir_dados:
        for rel in ["data/raw", "README.md", "alimentacao.md"]:
            src = ROOT / rel
            if src.exists():
                cmd.extend(["--add-data", _add_data_arg(src, rel)])

    # Os hooks oficiais do PyInstaller já tratam PySide6, mas esses imports
    # explícitos reduzem falhas em ambientes Windows com builds limpos.
    cmd.extend([
        "--hidden-import", "PySide6.QtCore",
        "--hidden-import", "PySide6.QtGui",
        "--hidden-import", "PySide6.QtWidgets",
        "main.py",
    ])
    _run(cmd)
    _write_launcher(name)


def _write_launcher(name: str) -> None:
    dist_dir = ROOT / "dist" / name
    if not dist_dir.exists():
        return
    bat = dist_dir / "ABRIR_APRESENTACAO_A3.bat"
    bat.write_text(
        f"@echo off\r\ncd /d %~dp0\r\n{name}.exe\r\npause\r\n",
        encoding="utf-8",
    )
    readme = dist_dir / "LEIA_PRIMEIRA_EXECUCAO.txt"
    readme.write_text(
        "Abra ABRIR_APRESENTACAO_A3.bat ou execute o .exe.\n"
        "Na primeira abertura, se data/processed/catalogo_simulacao ou o perfil OpenCV não existirem,\n"
        "o programa prepara automaticamente um catálogo com 500 peças e treina o perfil padrão.\n"
        "Se data/raw/mvtec/metal_nut não existir, uma base demo será criada como fallback.\n",
        encoding="utf-8",
    )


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
    parser.add_argument("--onefile", action="store_true", help="gera executável único; para apresentação prefira onedir")
    parser.add_argument("--console", action="store_true", help="mantém console para diagnóstico")
    parser.add_argument("--incluir-dados", action="store_true", default=True, help="inclui data/raw, README e alimentacao.md no dist")
    args = parser.parse_args()

    icon = Path(args.icone) if args.icone else None
    if args.modo == "pyinstaller":
        _build_pyinstaller(args.nome, icon, args.onefile, args.console, args.incluir_dados)
    else:
        _build_pyside6_deploy(ROOT / "main.py")


if __name__ == "__main__":
    main()
