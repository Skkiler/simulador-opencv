"""Interface por linha de comando."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from src.application.factory import montar_componentes
from src.application.bootstrap import ensure_presentation_ready
from src.domain.value_objects import ConfiguracaoSimulacao
from src.infrastructure.dataset.demo_factory import gerar_base_demo
from src.infrastructure.dataset.mvtec_preprocessor import MVTecDatasetPreprocessor
from src.infrastructure.vision.vision_calibrator import VisionCalibrationWorkflow
from src.simulation.experiment_runner import ExperimentRunner


def _caminho_padrao_dataset() -> Path:
    return Path("data/raw/mvtec/metal_nut")


def _config_from_args(args: argparse.Namespace) -> ConfiguracaoSimulacao:
    return ConfiguracaoSimulacao(
        limite_amostras=getattr(args, "limite", 40),
        semente=getattr(args, "semente", 42),
        dificuldade=getattr(args, "dificuldade", "medio"),
        competencia_humana=getattr(args, "competencia", "alta"),
        quantidade_humanos=getattr(args, "humanos", 9),
        quantidade_esteiras_maquina=getattr(args, "maquinas", 1),
        taxa_aceite_visual=getattr(args, "taxa_aceite_visual", 0.24),
        tolerancia_tamanho_relativa=getattr(args, "tol_tamanho", 0.12),
        tolerancia_deformacao=getattr(args, "tol_deformacao", 0.18),
        fator_tempo=float(getattr(args, "tempo", 1.0)),
        perfil_visual_path=str(getattr(args, "perfil", "") or ""),
    )


def cmd_demo(args: argparse.Namespace) -> None:
    base = gerar_base_demo(Path(args.destino), total_boas=args.boas, total_defeitos=args.defeitos, semente=args.semente)
    print(f"Base demo criada em: {base}")


def cmd_preparar_mvtec(args: argparse.Namespace) -> None:
    r = MVTecDatasetPreprocessor(args.semente).preparar_categoria(Path(args.origem), Path(args.destino), args.categoria)
    print(f"Categoria preparada em: {r.destino}\nImagens encontradas: {r.arquivos_processados}")


def cmd_aumentar_dataset(args: argparse.Namespace) -> None:
    r = MVTecDatasetPreprocessor(args.semente).aumentar_categoria(Path(args.dataset), args.variantes, args.incluir_treino, args.intensidade)
    print(f"Aumento concluído em: {r.destino}\nImagens originais: {r.arquivos_processados}\nImagens geradas: {r.arquivos_gerados}")


def cmd_preparar_catalogo(args: argparse.Namespace) -> None:
    r = MVTecDatasetPreprocessor(args.semente).criar_catalogo_simulacao(Path(args.dataset), Path(args.destino), args.total, args.variantes, args.taxa_defeito)
    print(f"Catálogo criado em: {r.destino}\nFonte real lida: {r.arquivos_processados}\nPeças enfileiradas: {r.arquivos_gerados}")


def cmd_limpar_gerados(args: argparse.Namespace) -> None:
    r = MVTecDatasetPreprocessor(args.semente).limpar_gerados(
        Path(args.dataset) if args.dataset else None,
        Path(args.catalogo) if args.catalogo else None,
        remover_aug=not args.manter_aug,
    )
    print(f"Limpeza concluída. Itens removidos/varridos: {r.arquivos_processados}. Alvo: {r.destino}")


def cmd_regenerar_catalogo(args: argparse.Namespace) -> None:
    r = MVTecDatasetPreprocessor(args.semente).regenerar_catalogo_simulacao(
        Path(args.dataset),
        Path(args.destino),
        args.total,
        args.variantes,
        args.taxa_defeito,
        limpar_aug=args.limpar_aug,
    )
    print(f"Catálogo regenerado em: {r.destino}\nFonte real lida: {r.arquivos_processados}\nPeças enfileiradas: {r.arquivos_gerados}")


def cmd_fonte_real(_args: argparse.Namespace) -> None:
    print("Fonte real recomendada: MVTec AD, categoria metal_nut.")
    print("Página oficial: https://www.mvtec.com/research-teaching/datasets/mvtec-ad")
    print("Depois de baixar: python main.py preparar-mvtec --origem <arquivo-ou-pasta> --destino data/raw/mvtec --categoria metal_nut")
    print("Depois: python main.py preparar-catalogo --dataset data/raw/mvtec/metal_nut --destino data/processed/catalogo_simulacao --total 120")


def cmd_simular(args: argparse.Namespace) -> None:
    config = _config_from_args(args)
    config.limite_amostras = args.limite
    resultado = ExperimentRunner(Path(args.dataset), config).run(Path(args.resultados), args.limite)
    sistema = resultado["metricas"]["sistema"]
    print(f"Simulação concluída com {resultado['total']} peças. Saída: {resultado['saida']}")
    print(
        f"Maq acc={sistema['acuracia']:.2%}, prec={sistema['precisao']:.2%}, rec={sistema['recall']:.2%}, "
        f"F1={sistema['f1_score']:.2%}, p/h={sistema['pecas_h']:.1f}, gargalo={sistema['gargalo_principal']}"
    )


def cmd_treinar_opencv(args: argparse.Namespace) -> None:
    config = _config_from_args(args)
    _celula, _ops, repo, inspetor = montar_componentes(Path(args.dataset), config)
    samples = repo.listar_amostras(None)
    resultado = VisionCalibrationWorkflow(inspetor, seed=args.semente).run(samples, Path(args.saida), args.train_ratio, args.val_ratio)
    print(f"Treinamento/calibração OpenCV concluído em: {args.saida}")
    print(f"Limiar escolhido: {resultado['limiar_escolhido']}")
    print(f"Métricas de validação: {resultado['metricas_validacao']}")
    print(f"Métricas de teste: {resultado['metricas_teste']}")


def cmd_ensaio(args: argparse.Namespace) -> None:
    config = _config_from_args(args)
    config.limite_amostras = args.total
    resultado = ExperimentRunner(Path(args.dataset), config).run(Path(args.saida), args.total)
    print(f"Ensaio concluído com {resultado['total']} peças. Saída: {resultado['saida']}")


def cmd_preparar_execucao(args: argparse.Namespace) -> None:
    config = _config_from_args(args)
    resultado = ensure_presentation_ready(
        config,
        total_catalogo=args.total,
        variantes=args.variantes,
        taxa_defeito=args.taxa_defeito,
        force=args.force,
    )
    print("Preparação concluída.")
    print(f"Catálogo: {resultado.catalogo}")
    print(f"Perfil: {resultado.perfil}")
    print(f"Total catálogo: {resultado.total_catalogo}")


def cmd_pacote(args: argparse.Namespace) -> None:
    import subprocess
    cmd = [sys.executable, "scripts/build_executavel.py", "--modo", "pyinstaller", "--nome", args.nome]
    if args.console:
        cmd.append("--console")
    if args.onefile:
        cmd.append("--onefile")
    if args.incluir_dados:
        cmd.append("--incluir-dados")
    if args.icone:
        cmd.extend(["--icone", args.icone])
    print("Executando build:", " ".join(cmd))
    subprocess.check_call(cmd)


def cmd_game(args: argparse.Namespace) -> None:
    from src.presentation.qt_industrial_simulator import iniciar_interface_qt

    iniciar_interface_qt(Path(args.dataset), _config_from_args(args))


def _args_cenario(p: argparse.ArgumentParser) -> None:
    p.add_argument("--dificuldade", choices=["facil", "medio", "dificil"], default="medio")
    p.add_argument("--competencia", choices=["media", "alta", "elite"], default="alta")
    p.add_argument("--limite", type=int, default=40)
    p.add_argument("--humanos", type=int, default=9)
    p.add_argument("--maquinas", type=int, default=1)
    p.add_argument("--taxa-aceite-visual", dest="taxa_aceite_visual", type=float, default=0.24)
    p.add_argument("--tol-tamanho", type=float, default=0.12)
    p.add_argument("--tol-deformacao", type=float, default=0.18)
    p.add_argument(
        "--tempo",
        type=float,
        choices=[0.5, 1.0, 2.0, 4.0, 8.0],
        default=1.0,
        help="fator de aceleração temporal",
    )
    p.add_argument("--perfil", default="", help="perfil_visual_calibrado.json a carregar no inspetor OpenCV")
    p.add_argument("--semente", type=int, default=42)


def main() -> None:
    parser = argparse.ArgumentParser(description="Simulador de inspeção OpenCV vs humanos.")
    sub = parser.add_subparsers(dest="comando", required=True)

    p = sub.add_parser("demo")
    p.add_argument("--destino", default="data/raw/mvtec")
    p.add_argument("--boas", type=int, default=30)
    p.add_argument("--defeitos", type=int, default=30)
    p.add_argument("--semente", type=int, default=42)
    p.set_defaults(func=cmd_demo)

    p = sub.add_parser("preparar-mvtec")
    p.add_argument("--origem", required=True)
    p.add_argument("--destino", default="data/raw/mvtec")
    p.add_argument("--categoria", default="metal_nut")
    p.add_argument("--semente", type=int, default=42)
    p.set_defaults(func=cmd_preparar_mvtec)

    p = sub.add_parser("aumentar-dataset")
    p.add_argument("--dataset", default=str(_caminho_padrao_dataset()))
    p.add_argument("--variantes", type=int, default=2)
    p.add_argument("--incluir-treino", action="store_true")
    p.add_argument("--intensidade", choices=["leve", "medio", "forte"], default="medio")
    p.add_argument("--semente", type=int, default=42)
    p.set_defaults(func=cmd_aumentar_dataset)

    p = sub.add_parser("preparar-catalogo")
    p.add_argument("--dataset", default=str(_caminho_padrao_dataset()))
    p.add_argument("--destino", default="data/processed/catalogo_simulacao")
    p.add_argument("--total", type=int, default=120)
    p.add_argument("--variantes", type=int, default=1)
    p.add_argument("--taxa-defeito", type=float, default=0.28)
    p.add_argument("--semente", type=int, default=42)
    p.set_defaults(func=cmd_preparar_catalogo)

    p = sub.add_parser("limpar-gerados")
    p.add_argument("--dataset", default=str(_caminho_padrao_dataset()))
    p.add_argument("--catalogo", default="data/processed/catalogo_simulacao")
    p.add_argument("--manter-aug", action="store_true")
    p.add_argument("--semente", type=int, default=42)
    p.set_defaults(func=cmd_limpar_gerados)

    p = sub.add_parser("regenerar-catalogo")
    p.add_argument("--dataset", default=str(_caminho_padrao_dataset()))
    p.add_argument("--destino", default="data/processed/catalogo_simulacao")
    p.add_argument("--total", type=int, default=120)
    p.add_argument("--variantes", type=int, default=1)
    p.add_argument("--taxa-defeito", type=float, default=0.28)
    p.add_argument("--limpar-aug", action="store_true")
    p.add_argument("--semente", type=int, default=42)
    p.set_defaults(func=cmd_regenerar_catalogo)

    p = sub.add_parser("fonte-real")
    p.set_defaults(func=cmd_fonte_real)

    p = sub.add_parser("simular")
    p.add_argument("--dataset", default=str(_caminho_padrao_dataset()))
    p.add_argument("--resultados", default="data/results")
    _args_cenario(p)
    p.set_defaults(func=cmd_simular)

    p = sub.add_parser("game")
    p.add_argument("--dataset", default=str(_caminho_padrao_dataset()))
    _args_cenario(p)
    p.set_defaults(func=cmd_game)

    p = sub.add_parser("treinar-opencv")
    p.add_argument("--dataset", default=str(_caminho_padrao_dataset()))
    p.add_argument("--saida", default="data/results/treinamento_opencv")
    p.add_argument("--train-ratio", type=float, default=0.60)
    p.add_argument("--val-ratio", type=float, default=0.20)
    _args_cenario(p)
    p.set_defaults(func=cmd_treinar_opencv)

    p = sub.add_parser("ensaio")
    p.add_argument("--dataset", default=str(_caminho_padrao_dataset()))
    p.add_argument("--saida", default="data/results/ensaio")
    p.add_argument("--total", type=int, default=500)
    _args_cenario(p)
    p.set_defaults(func=cmd_ensaio)

    p = sub.add_parser("preparar-execucao")
    p.add_argument("--total", type=int, default=500)
    p.add_argument("--variantes", type=int, default=1)
    p.add_argument("--taxa-defeito", type=float, default=0.28)
    p.add_argument("--force", action="store_true")
    _args_cenario(p)
    p.set_defaults(func=cmd_preparar_execucao)

    p = sub.add_parser("pacote")
    p.add_argument("--nome", default="A3_Inspecao_OpenCV")
    p.add_argument("--icone", default="")
    p.add_argument("--onefile", action="store_true")
    p.add_argument("--console", action="store_true", help="mantém console visível para logs de primeira execução")
    p.add_argument("--incluir-dados", action="store_true", default=True, help="inclui data/raw no executável onedir")
    p.set_defaults(func=cmd_pacote)

    if len(sys.argv) == 1:
        # Executável sem argumentos abre diretamente a apresentação. A tela Qt
        # executa a preparação inicial quando catálogo/perfil ainda não existem.
        sys.argv.extend(["game", "--dataset", "data/processed/catalogo_simulacao", "--perfil", "data/results/treinamento_opencv/perfil_visual_calibrado.json", "--limite", "500", "--humanos", "9", "--maquinas", "3", "--tempo", "2.0"])

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
