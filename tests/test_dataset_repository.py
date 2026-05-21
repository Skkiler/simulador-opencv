from src.infrastructure.dataset.mvtec_repository import MVTecRepository


def test_repositorio_lista_amostras_demo(demo_dataset):
    repo = MVTecRepository(demo_dataset)
    amostras = repo.listar_amostras()
    assert amostras
    assert any(a.classe_esperada.value == "conforme" for a in amostras)
    assert any(a.classe_esperada.value == "nao_conforme" for a in amostras)
