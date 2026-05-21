from src.domain.value_objects import ConfiguracaoSimulacao
from src.simulation.experiment_runner import ExperimentRunner


def test_ensaio_exporta_artefatos_obrigatorios(demo_dataset, tmp_path):
    out = tmp_path / "ensaio"
    cfg = ConfiguracaoSimulacao(limite_amostras=8, quantidade_humanos=3, quantidade_esteiras_maquina=1, semente=13)
    result = ExperimentRunner(demo_dataset, cfg).run(out, total=8)

    assert result["total"] == 8
    obrigatorios = [
        "configuracao_execucao.json",
        "manifest_usado.csv",
        "perfil_visual_calibrado.json",
        "resultados_peca_a_peca.csv",
        "metricas_agregadas.json",
        "matriz_confusao.csv",
        "relatorio_resultados.md",
        "resumo_operadores.csv",
        "resumo_gargalos.csv",
        "eventos.jsonl",
    ]
    for nome in obrigatorios:
        assert (out / nome).exists(), f"faltando {nome}"
