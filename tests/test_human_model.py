from pathlib import Path

from src.domain.entities import AmostraPeca
from src.domain.enums import ClasseReal, TipoDefeito
from src.domain.value_objects import ParametrosHumanos
from src.simulation.human_operator_model import HumanOperatorModel


def test_tempo_humano_nunca_e_invalido():
    op = HumanOperatorModel(ParametrosHumanos(nome="Teste"), semente=1)
    amostra = AmostraPeca("p1", Path("fake.png"), ClasseReal.NAO_CONFORME, TipoDefeito.RISCO)
    resultado = op.inspecionar(amostra)
    assert resultado.tempo_total_s >= 2.75
    assert 0 <= resultado.confianca <= 1
