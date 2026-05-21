"""Interface por linha de comando."""
from __future__ import annotations
import argparse
from pathlib import Path
<<<<<<< HEAD
=======

>>>>>>> 5b469796278c0b3b1eee7c98c36312681a6dd212
from src.application.factory import montar_simulacao
from src.domain.value_objects import ConfiguracaoSimulacao
from src.infrastructure.dataset.demo_factory import gerar_base_demo
from src.infrastructure.dataset.mvtec_preprocessor import MVTecDatasetPreprocessor
<<<<<<< HEAD
=======
from src.infrastructure.logging.simulation_logger import SimulationLogger
>>>>>>> 5b469796278c0b3b1eee7c98c36312681a6dd212
from src.infrastructure.metrics.basic_metrics_calculator import BasicMetricsCalculator
from src.infrastructure.reports.csv_report_writer import CSVReportWriter
from src.infrastructure.reports.markdown_report_writer import MarkdownSummaryWriter


def _caminho_padrao_dataset() -> Path: return Path("data/raw/mvtec/metal_nut")

def _config_from_args(args: argparse.Namespace) -> ConfiguracaoSimulacao:
    return ConfiguracaoSimulacao(
        limite_amostras=getattr(args,"limite",40), semente=getattr(args,"semente",42), dificuldade=getattr(args,"dificuldade","medio"),
        competencia_humana=getattr(args,"competencia","alta"), quantidade_humanos=getattr(args,"humanos",9),
        quantidade_esteiras_maquina=getattr(args,"maquinas",1), taxa_aceite_visual=getattr(args,"taxa_aceite_visual",0.24),
        tolerancia_tamanho_relativa=getattr(args,"tol_tamanho",0.12), tolerancia_deformacao=getattr(args,"tol_deformacao",0.18),
    )

<<<<<<< HEAD
def cmd_demo(args):
    base=gerar_base_demo(Path(args.destino), total_boas=args.boas, total_defeitos=args.defeitos, semente=args.semente)
=======
def _config_from_args(args: argparse.Namespace) -> ConfiguracaoSimulacao:
    return ConfiguracaoSimulacao(
        limite_amostras=getattr(args, "limite", 40),
        semente=getattr(args, "semente", 42),
        dificuldade=getattr(args, "dificuldade", "medio"),
        competencia_humana=getattr(args, "competencia", "alta"),
    )


def cmd_demo(args: argparse.Namespace) -> None:
    destino = Path(args.destino)
    base = gerar_base_demo(destino, total_boas=args.boas, total_defeitos=args.defeitos, semente=args.semente)
>>>>>>> 5b469796278c0b3b1eee7c98c36312681a6dd212
    print(f"Base demo criada em: {base}")

def cmd_preparar_mvtec(args):
    r=MVTecDatasetPreprocessor(args.semente).preparar_categoria(Path(args.origem), Path(args.destino), args.categoria)
    print(f"Categoria preparada em: {r.destino}\nImagens encontradas: {r.arquivos_processados}")

<<<<<<< HEAD
def cmd_aumentar_dataset(args):
    r=MVTecDatasetPreprocessor(args.semente).aumentar_categoria(Path(args.dataset), args.variantes, args.incluir_treino, args.intensidade)
    print(f"Aumento concluído em: {r.destino}\nImagens originais: {r.arquivos_processados}\nImagens geradas: {r.arquivos_gerados}")

def cmd_preparar_catalogo(args):
    r=MVTecDatasetPreprocessor(args.semente).criar_catalogo_simulacao(Path(args.dataset), Path(args.destino), args.total, args.variantes, args.taxa_defeito)
    print(f"Catálogo criado em: {r.destino}\nFonte real lida: {r.arquivos_processados}\nPeças enfileiradas: {r.arquivos_gerados}")

def cmd_fonte_real(args):
    print("Fonte real recomendada: MVTec AD, categoria metal_nut.")
    print("Página oficial: https://www.mvtec.com/research-teaching/datasets/mvtec-ad")
    print("Depois de baixar: python main.py preparar-mvtec --origem <arquivo-ou-pasta> --destino data/raw/mvtec --categoria metal_nut")
    print("Depois: python main.py preparar-catalogo --dataset data/raw/mvtec/metal_nut --destino data/processed/catalogo_simulacao --total 120")
=======
def cmd_preparar_mvtec(args: argparse.Namespace) -> None:
    prep = MVTecDatasetPreprocessor(semente=args.semente)
    r = prep.preparar_categoria(Path(args.origem), Path(args.destino), categoria=args.categoria)
    print(f"Categoria preparada em: {r.destino}")
    print(f"Imagens encontradas: {r.arquivos_processados}")


def cmd_extrair_opencv(args: argparse.Namespace) -> None:
    prep = MVTecDatasetPreprocessor(semente=args.semente)
    r = prep.extrair_para_opencv(Path(args.dataset), Path(args.destino))
    print(f"Extração para OpenCV concluída em: {r.destino}")
    print(f"Amostras registradas no manifest: {r.arquivos_gerados}")


def cmd_aumentar_dataset(args: argparse.Namespace) -> None:
    prep = MVTecDatasetPreprocessor(semente=args.semente)
    r = prep.aumentar_categoria(
        Path(args.dataset),
        variantes_por_imagem=args.variantes,
        incluir_treino=args.incluir_treino,
        intensidade=args.intensidade,
    )
    print(f"Aumento concluído em: {r.destino}")
    print(f"Imagens originais processadas: {r.arquivos_processados}")
    print(f"Imagens aumentadas geradas: {r.arquivos_gerados}")


def cmd_simular(args: argparse.Namespace) -> None:
    config = _config_from_args(args)
    engine, repo, inspetor = montar_simulacao(Path(args.dataset), config)
    amostras = repo.listar_amostras(limite=args.limite)
    resultados_maquina, resultados_humanos, linhas = engine.executar(amostras)

    resultados = Path(args.resultados)
    csv_path = CSVReportWriter().salvar(linhas, resultados / "resultados_comparativos.csv")
    calc = BasicMetricsCalculator()
    sumarios = [calc.calcular(linhas, "maquina"), calc.calcular(linhas, "humanos")]
    md_path = MarkdownSummaryWriter().salvar_sumario(resultados / "relatorio_resultados.md", linhas, sumarios)
    inspetor.salvar_perfil(resultados / "perfil_visual_calibrado.json")
    logger = SimulationLogger()
    log_jsonl = logger.salvar_jsonl(resultados / "log_operacional_detalhado.jsonl", amostras, resultados_maquina, resultados_humanos)
    log_md = logger.salvar_markdown(resultados / "log_operacional_detalhado.md", amostras, resultados_maquina, resultados_humanos)

    print(f"Simulação concluída com {len(linhas)} peças.")
    print(f"Cenário: dificuldade={config.dificuldade}, competência humana={config.competencia_humana}")
    print(f"CSV: {csv_path}")
    print(f"Relatório: {md_path}")
    print(f"Log detalhado JSONL: {log_jsonl}")
    print(f"Log detalhado Markdown: {log_md}")
    for s in sumarios:
        print(f"{s.nome_agente}: acurácia={s.acuracia:.2%}, tempo médio={s.tempo_medio_s:.2f}s, produtividade={s.produtividade_pecas_h:.1f} peças/h")
>>>>>>> 5b469796278c0b3b1eee7c98c36312681a6dd212

def cmd_simular(args):
    config=_config_from_args(args); engine, repo, inspetor=montar_simulacao(Path(args.dataset), config); amostras=repo.listar_amostras(args.limite)
    _,_,linhas=engine.executar(amostras); resultados=Path(args.resultados)
    csv_path=CSVReportWriter().salvar(linhas, resultados/'resultados_comparativos.csv')
    calc=BasicMetricsCalculator(); sumarios=[calc.calcular(linhas,'maquina'), calc.calcular(linhas,'humanos')]
    md_path=MarkdownSummaryWriter().salvar_sumario(resultados/'relatorio_resultados.md', linhas, sumarios)
    inspetor.salvar_perfil(resultados/'perfil_visual_calibrado.json')
    print(f"Simulação concluída com {len(linhas)} peças. CSV: {csv_path}. Relatório: {md_path}")
    for s in sumarios: print(f"{s.nome_agente}: acc={s.acuracia:.2%}, tempo={s.tempo_medio_s:.2f}s, prod={s.produtividade_pecas_h:.1f} peças/h")

def cmd_game(args):
    from src.presentation.game_pygame import iniciar_interface_game
    iniciar_interface_game(Path(args.dataset), _config_from_args(args))

<<<<<<< HEAD
def _args_cenario(p):
    p.add_argument('--dificuldade', choices=['facil','medio','dificil'], default='medio')
    p.add_argument('--competencia', choices=['media','alta','elite'], default='alta')
    p.add_argument('--limite', type=int, default=40)
    p.add_argument('--humanos', type=int, default=9)
    p.add_argument('--maquinas', type=int, default=1)
    p.add_argument('--taxa-aceite-visual', dest='taxa_aceite_visual', type=float, default=0.24)
    p.add_argument('--tol-tamanho', type=float, default=0.12)
    p.add_argument('--tol-deformacao', type=float, default=0.18)
    p.add_argument('--semente', type=int, default=42)

def main():
    parser=argparse.ArgumentParser(description='Simulador de inspeção OpenCV vs humanos.')
    sub=parser.add_subparsers(dest='comando', required=True)
    p=sub.add_parser('demo'); p.add_argument('--destino', default='data/raw/mvtec'); p.add_argument('--boas',type=int,default=30); p.add_argument('--defeitos',type=int,default=30); p.add_argument('--semente',type=int,default=42); p.set_defaults(func=cmd_demo)
    p=sub.add_parser('preparar-mvtec'); p.add_argument('--origem',required=True); p.add_argument('--destino',default='data/raw/mvtec'); p.add_argument('--categoria',default='metal_nut'); p.add_argument('--semente',type=int,default=42); p.set_defaults(func=cmd_preparar_mvtec)
    p=sub.add_parser('aumentar-dataset'); p.add_argument('--dataset',default=str(_caminho_padrao_dataset())); p.add_argument('--variantes',type=int,default=2); p.add_argument('--incluir-treino',action='store_true'); p.add_argument('--intensidade',choices=['leve','medio','forte'],default='medio'); p.add_argument('--semente',type=int,default=42); p.set_defaults(func=cmd_aumentar_dataset)
    p=sub.add_parser('preparar-catalogo'); p.add_argument('--dataset',default=str(_caminho_padrao_dataset())); p.add_argument('--destino',default='data/processed/catalogo_simulacao'); p.add_argument('--total',type=int,default=120); p.add_argument('--variantes',type=int,default=1); p.add_argument('--taxa-defeito',type=float,default=0.28); p.add_argument('--semente',type=int,default=42); p.set_defaults(func=cmd_preparar_catalogo)
    p=sub.add_parser('fonte-real'); p.set_defaults(func=cmd_fonte_real)
    p=sub.add_parser('simular'); p.add_argument('--dataset',default=str(_caminho_padrao_dataset())); p.add_argument('--resultados',default='data/results'); _args_cenario(p); p.set_defaults(func=cmd_simular)
    p=sub.add_parser('game'); p.add_argument('--dataset',default=str(_caminho_padrao_dataset())); _args_cenario(p); p.set_defaults(func=cmd_game)
    args=parser.parse_args(); args.func(args)
if __name__=='__main__': main()
=======
    config = _config_from_args(args)
    iniciar_interface_game(Path(args.dataset), config)


def _adicionar_args_cenario(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--dificuldade", choices=["facil", "medio", "dificil"], default="medio")
    parser.add_argument("--competencia", choices=["media", "alta", "elite"], default="alta")
    parser.add_argument("--limite", type=int, default=40, help="quantidade máxima de peças")
    parser.add_argument("--semente", type=int, default=42)


def main() -> None:
    parser = argparse.ArgumentParser(description="Simulador de inspeção visual em esteira com OpenCV e modelo humano.")
    sub = parser.add_subparsers(dest="comando", required=True)

    p_demo = sub.add_parser("demo", help="gera base sintética demonstrativa")
    p_demo.add_argument("--destino", default="data/raw/mvtec", help="pasta onde a base demo será criada")
    p_demo.add_argument("--boas", type=int, default=30, help="quantidade de imagens boas")
    p_demo.add_argument("--defeitos", type=int, default=30, help="quantidade de imagens defeituosas")
    p_demo.add_argument("--semente", type=int, default=42)
    p_demo.set_defaults(func=cmd_demo)

    p_prep = sub.add_parser("preparar-mvtec", help="extrai/copia uma categoria MVTec para data/raw/mvtec")
    p_prep.add_argument("--origem", required=True, help="pasta extraída, .zip ou .tar da base MVTec")
    p_prep.add_argument("--destino", default="data/raw/mvtec", help="pasta destino")
    p_prep.add_argument("--categoria", default="metal_nut")
    p_prep.add_argument("--semente", type=int, default=42)
    p_prep.set_defaults(func=cmd_preparar_mvtec)

    p_ext = sub.add_parser("extrair-opencv", help="copia imagens MVTec para uma base processada com manifest.csv")
    p_ext.add_argument("--dataset", default=str(_caminho_padrao_dataset()), help="pasta da categoria metal_nut")
    p_ext.add_argument("--destino", default="data/processed/opencv", help="pasta processada de saída")
    p_ext.add_argument("--semente", type=int, default=42)
    p_ext.set_defaults(func=cmd_extrair_opencv)

    p_aug = sub.add_parser("aumentar-dataset", help="gera variações controladas das imagens para robustez")
    p_aug.add_argument("--dataset", default=str(_caminho_padrao_dataset()), help="pasta da categoria metal_nut")
    p_aug.add_argument("--variantes", type=int, default=2, help="quantidade de variações por imagem")
    p_aug.add_argument("--incluir-treino", action="store_true", help="também aumenta imagens de treino")
    p_aug.add_argument("--intensidade", choices=["leve", "media", "forte"], default="media", help="agressividade das variações")
    p_aug.add_argument("--semente", type=int, default=42)
    p_aug.set_defaults(func=cmd_aumentar_dataset)

    p_sim = sub.add_parser("simular", help="executa simulação e exporta resultados")
    p_sim.add_argument("--dataset", default=str(_caminho_padrao_dataset()), help="pasta da categoria metal_nut")
    p_sim.add_argument("--resultados", default="data/results", help="pasta de saída")
    _adicionar_args_cenario(p_sim)
    p_sim.set_defaults(func=cmd_simular)

    p_game = sub.add_parser("game", help="abre interface game-like para apresentação")
    p_game.add_argument("--dataset", default=str(_caminho_padrao_dataset()), help="pasta da categoria metal_nut")
    _adicionar_args_cenario(p_game)
    p_game.set_defaults(func=cmd_game)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
>>>>>>> 5b469796278c0b3b1eee7c98c36312681a6dd212
