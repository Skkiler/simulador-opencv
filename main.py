"""Ponto de entrada simples para executar o simulador.

Uso rápido:
    python main.py demo
    python main.py simular --limite 20
    python main.py game --limite 25
"""
from src.presentation.cli import main

if __name__ == "__main__":
    main()
