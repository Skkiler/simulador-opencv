import csv

from src.infrastructure.dataset.mvtec_preprocessor import MVTecDatasetPreprocessor


def test_manifest_catalogo_tem_campos_minimos(demo_dataset, tmp_path):
    out = tmp_path / "catalogo"
    prep = MVTecDatasetPreprocessor(semente=21)
    prep.criar_catalogo_simulacao(demo_dataset, out, total=12, variantes_por_real=1, taxa_defeito_sintetico=0.35)

    manifest = out / "manifest.csv"
    assert manifest.exists()
    with manifest.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        cols = set(reader.fieldnames or [])

    esperadas = {
        "id_peca",
        "caminho_imagem",
        "origem_real",
        "classe_esperada",
        "tipo_defeito",
        "massa_simulada_g",
        "dificuldade_visual",
        "status_catalogo",
        "transformacao_aplicada",
        "severidade_sintetica",
        "afeta_geometria",
        "afeta_textura",
        "afeta_iluminacao",
        "uso_metodologico",
        "seed",
        "observacao_proveniencia",
    }
    assert esperadas.issubset(cols)
