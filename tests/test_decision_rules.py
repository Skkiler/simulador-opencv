from pathlib import Path

from src.domain.entities import AmostraPeca, ResultadoMassa, ResultadoVisao
from src.domain.enums import ClasseReal, DecisaoInspecao
from src.domain.value_objects import AtributosGeometricos, ConfiguracaoTemposMaquina
from src.simulation.automated_cell import AutomatedInspectionCell


class SensorFalso:
    def __init__(self, ok=True):
        self.ok = ok
    def medir(self, amostra):
        return ResultadoMassa(12.0, self.ok, 11.0, 13.0)


class VisaoFalsa:
    def __init__(self, geometria=True, integridade=True):
        self.geometria = geometria
        self.integridade = integridade
    def calibrar(self, amostras):
        return None
    def inspecionar(self, amostra):
        return ResultadoVisao(True, True, self.geometria, self.integridade, 0.1, 0.9, AtributosGeometricos())


def test_peca_aprovada_quando_todos_criterios_ok():
    amostra = AmostraPeca("p1", Path("fake.png"), ClasseReal.CONFORME)
    celula = AutomatedInspectionCell(SensorFalso(True), VisaoFalsa(True, True), ConfiguracaoTemposMaquina())
    resultado = celula.processar(amostra)
    assert resultado.decisao == DecisaoInspecao.APROVADA


def test_peca_reprovada_quando_massa_falha():
    amostra = AmostraPeca("p1", Path("fake.png"), ClasseReal.CONFORME)
    celula = AutomatedInspectionCell(SensorFalso(False), VisaoFalsa(True, True), ConfiguracaoTemposMaquina())
    resultado = celula.processar(amostra)
    assert resultado.decisao == DecisaoInspecao.REPROVADA
