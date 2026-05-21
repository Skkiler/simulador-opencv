from src.domain.enums import ClasseReal
from src.infrastructure.dataset.mvtec_repository import MVTecRepository
from src.infrastructure.vision.opencv_vision_inspector import OpenCVVisionInspector


def test_opencv_inspecao_real_em_demo(demo_dataset):
    repo = MVTecRepository(demo_dataset)
    amostras = repo.listar_amostras()
    boas = [a for a in amostras if a.classe_esperada == ClasseReal.CONFORME]
    alvo = amostras[0]

    inspetor = OpenCVVisionInspector(margem_relativa=0.2)
    inspetor.calibrar(boas)
    resultado = inspetor.inspecionar(alvo)

    assert resultado.tempo_processamento_s > 0
    assert resultado.score_anomalia >= 0
    assert resultado.metodo_segmentacao
