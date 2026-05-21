from src.application.factory import montar_componentes
from src.domain.value_objects import ConfiguracaoSimulacao
from src.simulation.industrial_line_engine import IndustrialLineEngine, LineOptions


def test_motor_industrial_processa_lote_curto(demo_dataset):
    cfg = ConfiguracaoSimulacao(limite_amostras=10, quantidade_humanos=3, quantidade_esteiras_maquina=1, semente=7)
    celula, operadores, repo, _insp = montar_componentes(demo_dataset, cfg)
    amostras = repo.listar_amostras(limite=10)

    engine = IndustrialLineEngine(
        celula,
        operadores,
        amostras,
        LineOptions(intervalo=0.5, fator_tempo=1.0, quantidade_maquinas=1, quantidade_humanos=3),
    )
    engine.run_until_done(dt_wall=0.05, max_steps=200000)

    assert engine.done()
    rows = engine.comparative_rows()
    assert len(rows) == len(amostras)
    snap = engine.snapshot()
    assert "gargalo_principal" in snap.metrics_partial
