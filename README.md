# Simulador A3 de Inspeção Industrial (Qt + OpenCV + CLP/Ladder)

## Sumário
1. Objetivo estudantil
2. Escopo
3. Arquitetura
4. Fluxo da célula automatizada
5. Lógica CLP/Ladder
6. OpenCV clássico: segmentação, calibração, validação e teste
7. Dataset e proveniência
8. Modelo humano
9. Interface Qt
10. Instalação
11. Uso rápido
12. Treinamento rápido
13. Simulação visual
14. Ensaio em lote
15. Métricas
16. Gerar executável
17. Estrutura de pastas
18. Limitações e trabalhos futuros
19. Troubleshooting

## 1) Objetivo estudantil
Este projeto implementa uma célula virtual para comparar inspeção automatizada (massa + OpenCV + lógica CLP) com inspeção humana modelada. O foco é didático-técnico para relatório/seminário de automação industrial e visão computacional.

## 2) Escopo
- Simulação de esteira com pipeline (entrada, pesagem, câmera/OpenCV, decisão, saída).
- Modelo humano com variabilidade realista (fadiga, dúvida, distração, recuperação, aprendizado).
- CLP/Ladder virtual com tags rastreáveis.
- Ensaio em lote sem UI para gerar métricas e artefatos de relatório.

## 3) Arquitetura
```text
src/
  domain/
    entities.py
    enums.py
    value_objects.py

  simulation/
    industrial_line_engine.py
    plc_controller.py
    human_operator_model.py
    automated_cell.py
    experiment_runner.py

  infrastructure/
    dataset/
      mvtec_repository.py
      mvtec_preprocessor.py
    vision/
      opencv_vision_inspector.py
      vision_calibrator.py
    metrics/
      basic_metrics_calculator.py
      extended_metrics.py
    reports/
      csv_report_writer.py
      markdown_report_writer.py
      experiment_report_writer.py

  presentation/
    cli.py
    qt_industrial_simulator.py
    game_pygame.py  # compatibilidade

  scripts/
    build_executavel.py
```
Princípio central: a UI Qt renderiza snapshots do motor (`IndustrialLineEngine`) e não controla lógica industrial.

## 4) Fluxo da célula automatizada
Pipeline da máquina:
```text
entrada -> pesagem -> aguardando foto -> foto/OpenCV -> decisão -> saída
```
A esteira mantém cadência fixa e forma fila em gargalo. Não há teleporte lógico.

## 5) Lógica CLP/Ladder
Tags mínimas da automação:
- `S_ENTRADA`, `S_PESO_POS`, `T_PESAGEM_DN`, `MASSA_OK`, `MASSA_NG`
- `Q_MOTOR`, `Q_CAMERA_TRIGGER`, `VISION_BUSY`, `VISION_DONE`, `VISION_OK`, `VISION_NG`
- `Q_REJEITA`, `Q_APROVA`, `FALHA_VISAO`, `PECA_FINALIZADA`

Tags mínimas da bancada humana:
- `H_FILA_HUMANA`, `H_POSTO_LIVRE`, `H_POSTO_OCUPADO`, `H_PECA_CHEGANDO`, `H_ANALISANDO`
- `H_DECISAO`, `H_DECISAO_OK`, `H_DECISAO_NG`, `H_FADIGA_ALTA`, `H_PAUSA_RECUPERACAO`

`PlcController` mantém `tags` reais e `visible` com retenção curta (0.25–0.60s) para pulsos rápidos no Ladder.

## 6) OpenCV clássico: segmentação, calibração, validação e teste
### Segmentação
- Grayscale + CLAHE + blur.
- Candidatos de máscara: Otsu (normal/invertido), Triangle (normal/invertido), adaptive (gauss/mean, normal/invertido).
- Seleção por plausibilidade: área relativa, furo, proporção, circularidade, solidez.

### Atributos
- Área externa/interna, razão vazada, perímetro, circularidade, bbox, diâmetro equivalente.
- Solidez, extensão, deformação de contorno, razão contorno/hull.
- Densidade de bordas, contraste local, textura residual, assimetria, linearidade de riscos.

### Calibração formal
`VisionCalibrationWorkflow` exporta:
- `perfil_visual_calibrado.json`
- `metricas_validacao.json`
- `metricas_teste.json`
- `exemplos_falso_positivo.csv`
- `exemplos_falso_negativo.csv`
- `resumo_treinamento.md`

## 7) Dataset e proveniência
Fonte recomendada: MVTec AD (`metal_nut`).

Catálogo de simulação (`manifest.csv`) inclui:
- `id_peca`, `caminho_imagem`, `origem_real`, `classe_esperada`, `tipo_defeito`
- `massa_simulada_g`, `dificuldade_visual`, `status_catalogo`
- `transformacao_aplicada`, `severidade_sintetica`
- `afeta_geometria`, `afeta_textura`, `afeta_iluminacao`
- `uso_metodologico`, `seed`, `observacao_proveniencia`

Defeitos sintéticos são aplicados apenas na máscara de material da peça (não no fundo e não no furo central).

## 8) Modelo humano
Hipótese: operadores são competentes, porém variáveis.
- Fadiga acumulada por peça/dificuldade.
- Recuperação em ociosidade com pausas discretas.
- Dúvida em defeitos sutis aumenta tempo e reduz confiança.
- Distração baixa probabilidade, maior sob fadiga/repetição.
- Aprendizado gradual sem perfeição artificial.
- Motivos de erro: `erro_massa`, `erro_geometrico`, `erro_superficial`, `erro_pressa`, `erro_duvida`, `erro_fadiga`, `erro_conservador`.

## 9) Interface Qt
- Fullscreen (`F11`), pausa (`Espaço`), troca Ladder/processo (`L`), menu (`R`), velocidade (`+`/`-`), sair (`ESC`).
- UI desenha snapshots do motor, sem OpenCV pesado em `paintEvent`.
- Ladder exibe dois CLPs separados: automação/OpenCV e bancada humana.

## 10) Instalação
```bash
python -m venv venv
# Windows
venv\Scripts\activate
# Linux/macOS
source venv/bin/activate

pip install -r requirements.txt
```

## 11) Uso rápido
```bash
python main.py demo --boas 30 --defeitos 30
python main.py game --dataset data/raw/mvtec/metal_nut --limite 180 --humanos 9 --maquinas 2
```

## 12) Treinamento rápido
```bash
python main.py treinar-opencv --dataset data/raw/mvtec/metal_nut --saida data/results/treinamento_opencv
```

## 13) Simulação visual
```bash
python main.py game --dataset data/raw/mvtec/metal_nut --limite 120 --tempo 1
```

## 14) Ensaio em lote
```bash
python main.py ensaio --dataset data/processed/catalogo_simulacao --total 1000 --saida data/results/ensaio_1000
```
Artefatos exportados:
- `configuracao_execucao.json`
- `manifest_usado.csv`
- `perfil_visual_calibrado.json`
- `resultados_peca_a_peca.csv`
- `metricas_agregadas.json`
- `matriz_confusao.csv`
- `relatorio_resultados.md`
- `resumo_operadores.csv`
- `resumo_gargalos.csv`
- `eventos.jsonl`

## 15) Métricas
- Total, sucesso, falsas aprovações, falsas rejeições.
- Acurácia, precisão, recall, F1-score, matriz de confusão.
- Tempo médio, mediana, P95, P99, peças/min, peças/h.
- Utilização máquina/humanos, ociosidade, WIP médio, tempo médio em fila, gargalo principal.
- Falha de segmentação, furo não detectado.
- Score médio de anomalia por classe e acurácia por tipo de defeito.
- Custo composto: `falsa_aprovacao * peso_critico + falsa_rejeicao * peso_produtivo`.

## 16) Gerar executável
### PyInstaller
```bash
python scripts/build_executavel.py --modo pyinstaller --nome A3_Inspecao_OpenCV
```

### pyside6-deploy
```bash
python scripts/build_executavel.py --modo pyside6-deploy
```

Observações:
- Não embutir datasets grandes no executável por padrão.
- Se `data/raw/mvtec/metal_nut` não existir, o projeto gera base demo para não falhar silenciosamente.

## 17) Estrutura de pastas
```text
data/
  raw/       # MVTec e/ou base demo
  processed/ # catálogos gerados
  results/   # saídas de simulações/ensaios
```

## 18) Limitações e trabalhos futuros
- Massa é simulada (não vem de sensor físico real).
- CLP/Ladder é virtual, não integrado a PLC de campo.
- Modelo humano é hipótese estatística, não calibração com operadores reais.
- Próximos passos: integração com stream de câmera real e protocolo industrial (OPC UA/Modbus), além de validação com base física rotulada.

## 19) Troubleshooting
- `ModuleNotFoundError`: reative o `venv` e reinstale dependências.
- Qt não abre: verifique se `PySide6` está instalado no mesmo ambiente do Python usado.
- Dataset ausente: rode `python main.py demo` ou `python main.py preparar-mvtec ...`.
- Ensaio sem peças: valide caminhos e `manifest.csv` do catálogo.

## Atualização: fluxo de calibração e uso explícito do perfil OpenCV

A etapa `treinar-opencv` agora gera um perfil calibrado que pode ser usado explicitamente nos modos `simular`, `ensaio` e `game`. Isso evita que o treinamento fique desconectado da execução real. O fluxo recomendado é:

```bash
python main.py treinar-opencv --dataset data/raw/mvtec/metal_nut --saida data/results/treinamento_opencv
python main.py ensaio --dataset data/raw/mvtec/metal_nut --total 500 --perfil data/results/treinamento_opencv/perfil_visual_calibrado.json --saida data/results/ensaio_500
python main.py game --dataset data/raw/mvtec/metal_nut --perfil data/results/treinamento_opencv/perfil_visual_calibrado.json --limite 500
```

O calibrador passou a separar os dados com embaralhamento por semente e divisão estratificada por tipo de defeito. A calibração usa apenas peças conformes; a validação escolhe o limiar por custo, dando peso maior à falsa aprovação; o teste final roda sem retreino. O relatório de treinamento também exporta distribuições de score por classe e por tipo de defeito para facilitar a análise dos erros.

O cálculo de métricas por operador foi corrigido para comparar cada decisão humana com o gabarito da peça, e não com a decisão humana agregada. Isso impede acurácia inflada quando múltiplos operadores erram da mesma forma.

## Atualização: modo apresentação guiado

A interface Qt agora inicia como uma sequência curta de apresentação, antes da tela de configuração da simulação. Essa sequência foi alinhada ao relatório A3: primeiro apresenta a base conceitual da inspeção multicritério, depois a célula/esteira proposta, o mapa de variáveis de CLP, o pipeline OpenCV e o modelo humano. Só depois disso o usuário chega à tela de seleção de quantidade de peças, humanos, esteiras, dificuldade e velocidade. O objetivo é permitir que o mesmo executável funcione como apresentação de slides e como simulador.

Ordem da apresentação:

1. Fundamento do projeto: inspeção industrial, visão computacional e comparação metodológica.
2. Esteira proposta: entrada, pesagem, câmera, OpenCV, decisão e saída.
3. CLP/Ladder e variáveis: sinais da automação e sinais da bancada humana.
4. Pipeline OpenCV: imagem, grayscale, máscara, contorno, textura e decisão.
5. Modelo humano: processo sequencial, fadiga, dúvida, recuperação e motivos de erro.
6. Menu de configuração.
7. Simulação comparativa.

Durante a apresentação: `ENTER` ou `ESPAÇO` avança, `BACKSPACE` volta, `MENU` pula para configuração e `F11` alterna tela cheia.

## Atualização: diagnóstico OpenCV por peça

O treinamento agora exporta também `scores_validacao.csv` e `scores_teste.csv`. Esses arquivos registram score, decisão visual, método de segmentação, motivos de reprovação e atributos superficiais locais por peça. Eles devem ser usados para preencher a discussão técnica do relatório, especialmente quando houver falsa aprovação ou falsa rejeição. A intenção é evitar que o resultado do OpenCV seja tratado como caixa-preta.

A inspeção superficial ganhou atributos locais por setores da peça: `anomalia_setorial`, `mancha_local` e `risco_local`. Eles complementam os atributos globais e reduzem a chance de um risco/mancha pequeno desaparecer na média geral da peça.

## Apresentação guiada e primeira execução do executável

A interface Qt foi organizada para funcionar como uma apresentação curta antes da simulação. Ao abrir `python main.py game`, a sequência começa pelo roteiro, passa pelos fundamentos do problema, célula proposta, CLP/Ladder, visão computacional e modelo humano, e só depois chega ao menu de configuração. O objetivo é que a demonstração caiba em aproximadamente 5 minutos, reservando os slides para explicar a lógica e a tela final para mostrar a simulação.

Quando o programa é empacotado como executável onedir, ele pode ser aberto sem argumentos. Na primeira abertura, se o catálogo de simulação ou o perfil treinado não existirem, a própria aplicação prepara automaticamente um catálogo padrão com 500 peças e treina o perfil `perfil_visual_calibrado.json`. Esse processo é idempotente: depois de concluído, as próximas aberturas reutilizam os arquivos já gerados.

Para preparar manualmente os artefatos que o executável usaria na primeira abertura:

```bash
python main.py preparar-execucao --total 500 --variantes 1 --taxa-defeito 0.28 --tempo 2.0 --humanos 9 --maquinas 3
```

Para gerar o executável em modo onedir, que é o formato recomendado para apresentação:

```bash
python main.py pacote --nome A3_Inspecao_OpenCV
```

O build também pode ser chamado diretamente:

```bash
python scripts/build_executavel.py --modo pyinstaller --nome A3_Inspecao_OpenCV --incluir-dados
```

Após o build, abra `dist/A3_Inspecao_OpenCV/ABRIR_APRESENTACAO_A3.bat` ou execute `A3_Inspecao_OpenCV.exe`. Se `data/raw/mvtec/metal_nut` estiver presente no pacote, ele será usado como base visual. Se não estiver, uma base demo será criada como fallback para evitar falha na apresentação.
