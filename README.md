# Simulador A3 de Inspeção Industrial  
## Máquina OpenCV vs Bancada Humana em Esteira Virtual

> Projeto didático-científico de automação, visão computacional e simulação industrial para comparar uma célula automatizada de inspeção de peças em esteira com uma bancada humana parametrizada. O sistema combina OpenCV, catálogo visual baseado em MVTec AD, pesagem simulada, lógica CLP/Ladder virtual, modelo humano com fadiga/dúvida e interface Qt em formato de apresentação.

---

## Sumário

1. [Propósito do trabalho](#1-propósito-do-trabalho)  
2. [Resumo executivo](#2-resumo-executivo)  
3. [Base teórica e literatura usada](#3-base-teórica-e-literatura-usada)  
4. [Escopo da simulação](#4-escopo-da-simulação)  
5. [Requisitos e instalação](#5-requisitos-e-instalação)  
6. [Fluxo completo recomendado](#6-fluxo-completo-recomendado)  
7. [Como baixar e preparar o MVTec AD](#7-como-baixar-e-preparar-o-mvtec-ad)  
8. [Como gerar o catálogo com 500 peças](#8-como-gerar-o-catálogo-com-500-peças)  
9. [Como treinar o OpenCV](#9-como-treinar-o-opencv)  
10. [Como rodar o ensaio em lote](#10-como-rodar-o-ensaio-em-lote)  
11. [Como abrir a apresentação visual](#11-como-abrir-a-apresentação-visual)  
12. [Como gerar o executável](#12-como-gerar-o-executável)  
13. [Arquitetura do projeto](#13-arquitetura-do-projeto)  
14. [Lógica da célula automatizada](#14-lógica-da-célula-automatizada)  
15. [Pipeline OpenCV](#15-pipeline-opencv)  
16. [Modelo humano](#16-modelo-humano)  
17. [CLP virtual e Ladder](#17-clp-virtual-e-ladder)  
18. [Interface Qt e modo apresentação](#18-interface-qt-e-modo-apresentação)  
19. [Arquivos de saída e métricas](#19-arquivos-de-saída-e-métricas)  
20. [Interpretação científica dos resultados](#20-interpretação-científica-dos-resultados)  
21. [Limitações metodológicas](#21-limitações-metodológicas)  
22. [Solução de problemas](#22-solução-de-problemas)  
23. [Referências](#23-referências)

---

## 1. Propósito do trabalho

Este projeto foi desenvolvido para simular, em ambiente virtual, uma operação industrial de inspeção de peças em esteira. O objetivo central é comparar dois modos de avaliação de qualidade: uma célula automatizada baseada em massa simulada, visão computacional OpenCV e lógica CLP virtual; e uma bancada humana composta por operadores simulados, capazes, porém sujeitos a variáveis humanas esperadas, como fadiga, dúvida, distração e variação de tempo de análise.

A peça escolhida para a simulação é a categoria `metal_nut`, equivalente a uma porca metálica, por ser uma peça industrial simples, com geometria circular/vazada, contorno mensurável e defeitos visuais presentes na base MVTec AD. Essa escolha permite treinar e demonstrar técnicas de visão computacional em um objeto que possui características relevantes para inspeção: presença de furo, área externa, contorno, textura, riscos, manchas, deformações e variações superficiais.

O projeto não tenta afirmar que qualquer sistema OpenCV substitui automaticamente operadores reais. Ele propõe uma prova de conceito técnica para demonstrar como uma célula de automação poderia organizar dados, processar imagens, simular tomada de decisão e comparar produtividade e qualidade entre inspeção automatizada e inspeção humana em condições controladas.

---

## 2. Resumo executivo

O simulador possui três camadas principais. A primeira é a camada física simulada, responsável por representar a fila de peças, as esteiras, os postos de pesagem, câmera, decisão e bancada humana. A segunda é a camada de decisão, composta por massa simulada, OpenCV, repertório visual supervisionado, modelo humano e lógica de controle. A terceira é a camada de apresentação, construída em Qt/PySide6, que exibe uma sequência de slides didáticos e depois mostra a operação em tempo visual, com esteiras, operadores, score, Ladder e métricas.

Na célula automatizada, cada peça passa por três decisões: decisão física, decisão visual e decisão lógica. A decisão física vem da massa simulada; a decisão visual vem do OpenCV; e a decisão lógica combina os resultados para definir aprovação ou rejeição. No lado humano, cada operador recebe peças da mesma sequência e decide com base em um modelo probabilístico que considera competência, dificuldade, fadiga e incerteza.

O projeto permite rodar uma demonstração visual para seminário e também um ensaio em lote para gerar arquivos de relatório. O ensaio exporta CSVs, JSONs e Markdown com métricas como acurácia, precisão, recall, F1-score, falsas aprovações, falsas rejeições, produtividade, tempo médio por peça, utilização, gargalo e matriz de confusão.

---

## 3. Base teórica e literatura usada

A fundamentação do projeto combina quatro áreas: visão computacional industrial, inspeção humana, controle industrial e empacotamento de software.

A visão computacional é representada pelo OpenCV, biblioteca usada para leitura, segmentação, limiarização, extração de contornos, cálculo de propriedades geométricas e análise de textura. No projeto, o OpenCV mede atributos como área externa, área interna, razão de área vazada, circularidade, perímetro, solidez, extensão, intensidade média, densidade de bordas, assimetria e anomalias locais. Esses atributos são coerentes com técnicas clássicas de processamento de imagens, nas quais a peça é segmentada, o contorno é extraído e propriedades morfológicas são usadas para caracterizar o objeto.

A base visual usada como referência é o MVTec AD, um dataset público de detecção de anomalias industriais. A categoria `metal_nut` oferece imagens de peças metálicas com exemplos normais e defeituosos. O dataset é adequado ao projeto porque foi construído para problemas de inspeção visual industrial, nos quais há treino com imagens conformes e teste com imagens normais e anômalas.

A lógica de controle é inspirada em CLP e Ladder. O projeto não se comunica com um CLP físico real, mas implementa uma estrutura virtual de tags, bobinas e sinais lógicos. Essa decisão aproxima a simulação da forma como sistemas industriais são pensados: sensores produzem sinais, temporizadores estabilizam etapas, atuadores recebem comandos e a lógica sequencial define o comportamento da esteira. A norma IEC 61131-3, discutida em materiais da PLCopen, define linguagens de programação de controladores programáveis, incluindo Ladder Diagram, Function Block Diagram, Structured Text e Sequential Function Chart.

A inspeção humana é modelada como uma hipótese parametrizada. Os operadores não são tratados como “ruins” ou caricatos. Eles são capazes, possuem competência configurável e podem acertar com alta frequência. A diferença em relação à automação aparece por variáveis esperadas em tarefas repetitivas: cansaço acumulado, dúvida em defeitos sutis, distração eventual, tempo de análise variável e recuperação parcial em períodos de ociosidade.

O empacotamento do simulador usa PyInstaller e PySide6/Qt. A escolha por executável `onedir` é recomendada para este projeto porque a aplicação depende de arquivos de dados, bibliotecas Qt, imagens, perfil treinado e resultados gerados na primeira execução.

---

## 4. Escopo da simulação

O escopo do projeto inclui:

- geração de catálogo de simulação com 500 peças;
- uso da base `metal_nut` do MVTec AD;
- criação de defeitos sintéticos realistas sobre a região material da peça;
- calibração do OpenCV com peças conformes;
- treinamento de repertório supervisionado para o catálogo fechado;
- simulação da pesagem;
- simulação da inspeção visual;
- simulação da decisão lógica da célula automatizada;
- simulação de bancada humana com 1 a 9 operadores;
- simulação de 1 a 3 esteiras/máquinas automatizadas;
- apresentação visual em Qt;
- tela Ladder com tags reais do motor de simulação;
- exportação de métricas e relatórios.

Fora do escopo atual estão sensores físicos reais, CLP real, câmera industrial conectada, integração OPC UA/Modbus e validação com operadores humanos reais. Esses itens são caminhos naturais para continuidade do projeto.

---

## 5. Requisitos e instalação

### 5.1. Requisitos

O projeto foi estruturado para Python. As dependências principais estão em `requirements.txt`:

```text
numpy
opencv-python
PySide6
pytest
pyinstaller
```

### 5.2. Criar ambiente virtual

No Windows PowerShell:

```powershell
python -m venv venv
.\venv\Scripts\activate
pip install --upgrade pip
pip install -r requirements.txt
```

No Linux/macOS:

```bash
python -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

### 5.3. Testar instalação

```bash
python -m pytest -q
```

Resultado esperado:

```text
11 passed
```

---

## 6. Fluxo completo recomendado

Este é o fluxo ideal para gerar os dados finais do relatório e abrir a apresentação visual:

```powershell
python -m pytest -q
```

```powershell
python main.py limpar-gerados --dataset data/raw/mvtec/metal_nut --catalogo data/processed/catalogo_simulacao
```

```powershell
python main.py preparar-catalogo --dataset data/raw/mvtec/metal_nut --destino data/processed/catalogo_simulacao --total 500 --variantes 1 --taxa-defeito 0.28 --semente 42
```

```powershell
python main.py treinar-opencv --dataset data/processed/catalogo_simulacao --saida data/results/treinamento_opencv --semente 42
```

```powershell
python main.py ensaio --dataset data/processed/catalogo_simulacao --total 500 --saida data/results/ensaio_500 --perfil data/results/treinamento_opencv/perfil_visual_calibrado.json --humanos 9 --maquinas 3 --tempo 2.0 --semente 42
```

```powershell
python main.py game --dataset data/processed/catalogo_simulacao --perfil data/results/treinamento_opencv/perfil_visual_calibrado.json --limite 500 --humanos 9 --maquinas 3 --tempo 2.0
```

### One-liner para PowerShell

```powershell
python -m pytest -q; python main.py limpar-gerados --dataset data/raw/mvtec/metal_nut --catalogo data/processed/catalogo_simulacao; python main.py preparar-catalogo --dataset data/raw/mvtec/metal_nut --destino data/processed/catalogo_simulacao --total 500 --variantes 1 --taxa-defeito 0.28 --semente 42; python main.py treinar-opencv --dataset data/processed/catalogo_simulacao --saida data/results/treinamento_opencv --semente 42; python main.py ensaio --dataset data/processed/catalogo_simulacao --total 500 --saida data/results/ensaio_500 --perfil data/results/treinamento_opencv/perfil_visual_calibrado.json --humanos 9 --maquinas 3 --tempo 2.0 --semente 42; python main.py game --dataset data/processed/catalogo_simulacao --perfil data/results/treinamento_opencv/perfil_visual_calibrado.json --limite 500 --humanos 9 --maquinas 3 --tempo 2.0
```

---

## 7. Como baixar e preparar o MVTec AD

A base recomendada é o MVTec AD, categoria `metal_nut`.

### 7.1. Estrutura esperada

Depois de baixar e extrair a base, o projeto espera encontrar a categoria neste formato:

```text
data/raw/mvtec/metal_nut/
├── train/
│   └── good/
│       ├── 000.png
│       ├── 001.png
│       └── ...
└── test/
    ├── good/
    ├── bent/
    ├── color/
    ├── flip/
    ├── scratch/
    └── ...
```

### 7.2. Preparar a categoria automaticamente

Se você tiver o `.zip`, `.tar`, `.tar.gz`, `.tgz`, `.tar.xz` ou uma pasta extraída do MVTec:

```powershell
python main.py preparar-mvtec --origem CAMINHO_DO_ARQUIVO_OU_PASTA --destino data/raw/mvtec --categoria metal_nut
```

O script procura a categoria `metal_nut`, valida a existência das pastas `train` e `test`, e copia a estrutura para:

```text
data/raw/mvtec/metal_nut
```

### 7.3. Criar base demo quando não houver MVTec

Se a base real não estiver disponível, é possível criar uma base demonstrativa:

```powershell
python main.py demo --destino data/raw/mvtec --boas 80 --defeitos 80 --semente 42
```

A base demo serve para abrir a apresentação, testar interface e validar o fluxo. Para relatório final, o MVTec real é mais adequado.

---

## 8. Como gerar o catálogo com 500 peças

O catálogo de simulação é uma fila de peças. Ele contém imagens, rótulos, massa simulada, dificuldade visual, proveniência, transformações aplicadas e status de conformidade.

### 8.1. Limpar catálogo antigo

```powershell
python main.py limpar-gerados --dataset data/raw/mvtec/metal_nut --catalogo data/processed/catalogo_simulacao
```

### 8.2. Criar catálogo com 500 peças

```powershell
python main.py preparar-catalogo --dataset data/raw/mvtec/metal_nut --destino data/processed/catalogo_simulacao --total 500 --variantes 1 --taxa-defeito 0.28 --semente 42
```

Parâmetros principais:

| Parâmetro | Função |
|---|---|
| `--total 500` | define o tamanho da fila de simulação |
| `--variantes 1` | permite variações leves de câmera/iluminação/foco |
| `--taxa-defeito 0.28` | define chance de gerar defeitos sintéticos em peças conformes |
| `--semente 42` | mantém reprodutibilidade |

### 8.3. Arquivo `manifest.csv`

O catálogo gera:

```text
data/processed/catalogo_simulacao/manifest.csv
```

Esse arquivo registra:

- `id_peca`;
- caminho da imagem;
- origem real;
- classe esperada;
- tipo de defeito;
- massa simulada;
- dificuldade visual;
- transformação aplicada;
- severidade sintética;
- se afeta geometria, textura ou iluminação;
- uso metodológico;
- seed;
- proveniência.

Esse manifesto é importante porque transforma a simulação em um experimento rastreável.

---

## 9. Como treinar o OpenCV

O treinamento formal é executado com:

```powershell
python main.py treinar-opencv --dataset data/processed/catalogo_simulacao --saida data/results/treinamento_opencv --semente 42
```

O treinamento faz duas coisas diferentes.

Primeiro, calibra o OpenCV clássico com peças conformes. Essa etapa mede atributos geométricos e visuais de referência, como área, furo, circularidade, solidez, textura e cor local. O resultado é um perfil de limites e pesos.

Segundo, treina uma biblioteca supervisionada de repertório visual. Essa biblioteca usa descritores extraídos com OpenCV e associa cada referência ao gabarito do catálogo. No modo de demonstração com catálogo fechado, esse repertório permite alta precisão porque a máquina reconhece o conjunto visual esperado.

### 9.1. Arquivos gerados no treinamento

```text
data/results/treinamento_opencv/
├── perfil_visual_calibrado.json
├── metricas_validacao.json
├── metricas_teste.json
├── metricas_validacao_classico.json
├── metricas_teste_classico.json
├── scores_validacao.csv
├── scores_teste.csv
├── exemplos_falso_positivo.csv
├── exemplos_falso_negativo.csv
└── resumo_treinamento.md
```

### 9.2. Diferença entre métrica final e métrica clássica

O projeto salva dois tipos de métrica:

| Arquivo | Interpretação |
|---|---|
| `metricas_teste.json` | desempenho do perfil final com repertório supervisionado |
| `metricas_teste_classico.json` | desempenho do OpenCV clássico sem repertório supervisionado |

Essa separação é metodologicamente importante. O OpenCV clássico mostra a capacidade de regras visuais explicáveis; o perfil final mostra o desempenho após treinamento supervisionado no catálogo.

---

## 10. Como rodar o ensaio em lote

O ensaio em lote roda a simulação completa sem depender da interface visual. Ele é indicado para gerar dados para o relatório.

```powershell
python main.py ensaio --dataset data/processed/catalogo_simulacao --total 500 --saida data/results/ensaio_500 --perfil data/results/treinamento_opencv/perfil_visual_calibrado.json --humanos 9 --maquinas 3 --tempo 2.0 --semente 42
```

Parâmetros relevantes:

| Parâmetro | Função |
|---|---|
| `--dataset` | base ou catálogo a ser processado |
| `--total` | número de peças processadas |
| `--saida` | pasta onde os resultados serão exportados |
| `--perfil` | perfil visual treinado |
| `--humanos` | número de operadores humanos, de 1 a 9 |
| `--maquinas` | número de esteiras/máquinas, de 1 a 3 |
| `--tempo` | fator de aceleração temporal: 0.5, 1, 2, 4 ou 8 |
| `--semente` | reprodutibilidade |

---

## 11. Como abrir a apresentação visual

A interface visual é aberta com:

```powershell
python main.py game --dataset data/processed/catalogo_simulacao --perfil data/results/treinamento_opencv/perfil_visual_calibrado.json --limite 500 --humanos 9 --maquinas 3 --tempo 2.0
```

A apresentação começa com slides didáticos e depois permite configurar a simulação. O objetivo é servir tanto como demonstração quanto como apoio visual para o seminário.

### 11.1. Controles principais

| Tecla | Ação |
|---|---|
| `ENTER` ou `ESPAÇO` | avançar slides / confirmar |
| `BACKSPACE` | voltar slide |
| `F11` | alternar tela cheia |
| `L` | alternar Ladder/processo durante simulação |
| `+` | aumentar velocidade temporal |
| `-` | reduzir velocidade temporal |
| `R` | voltar ao menu |
| `ESC` | sair |

Também há botões clicáveis na interface.

---

## 12. Como gerar o executável

O projeto possui script de build em:

```text
scripts/build_executavel.py
```

### 12.1. Instalar dependências

```powershell
pip install -r requirements.txt
```

### 12.2. Gerar executável em modo `onedir`

```powershell
python scripts/build_executavel.py --modo pyinstaller --nome A3_Inspecao_OpenCV --incluir-dados
```

Ou pelo comando do próprio projeto:

```powershell
python main.py pacote --nome A3_Inspecao_OpenCV
```

O formato recomendado é `onedir`, porque o projeto usa PySide6, dados visuais, arquivos gerados e perfil treinado. O resultado esperado é:

```text
dist/A3_Inspecao_OpenCV/
├── A3_Inspecao_OpenCV.exe
├── ABRIR_APRESENTACAO_A3.bat
├── LEIA_PRIMEIRA_EXECUCAO.txt
└── _internal/
```

### 12.3. Gerar com console para diagnóstico

Durante testes, recomenda-se compilar com console:

```powershell
python scripts/build_executavel.py --modo pyinstaller --nome A3_Inspecao_OpenCV --incluir-dados --console
```

Depois que tudo estiver funcionando, gere sem `--console`:

```powershell
python scripts/build_executavel.py --modo pyinstaller --nome A3_Inspecao_OpenCV --incluir-dados
```

### 12.4. Primeira execução do executável

Ao abrir o executável sem argumentos, ele tenta abrir a apresentação. Se não encontrar catálogo ou perfil treinado, executa automaticamente a preparação inicial:

- verifica a base `data/raw/mvtec/metal_nut`;
- cria base demo se não houver base real;
- gera catálogo padrão com 500 peças;
- calibra o OpenCV;
- treina repertório supervisionado;
- salva o perfil em `data/results/treinamento_opencv/perfil_visual_calibrado.json`.

Essa etapa é idempotente: depois de concluída, as próximas aberturas reaproveitam os arquivos já gerados.

---

## 13. Arquitetura do projeto

A arquitetura separa domínio, infraestrutura, simulação, apresentação e scripts. Essa separação facilita testes, manutenção e evolução.

```text
src/
├── domain/
│   ├── entities.py
│   ├── enums.py
│   └── value_objects.py
├── interfaces/
│   ├── controllers.py
│   ├── inspectors.py
│   ├── reporters.py
│   ├── repositories.py
│   └── sensors.py
├── application/
│   ├── bootstrap.py
│   └── factory.py
├── infrastructure/
│   ├── dataset/
│   │   ├── demo_factory.py
│   │   ├── mvtec_preprocessor.py
│   │   └── mvtec_repository.py
│   ├── io/
│   │   └── opencv_io.py
│   ├── metrics/
│   │   ├── basic_metrics_calculator.py
│   │   └── extended_metrics.py
│   ├── reports/
│   │   ├── csv_report_writer.py
│   │   ├── experiment_report_writer.py
│   │   └── markdown_report_writer.py
│   ├── sensors/
│   │   └── simulated_mass_sensor.py
│   └── vision/
│       ├── opencv_vision_inspector.py
│       └── vision_calibrator.py
├── simulation/
│   ├── automated_cell.py
│   ├── human_operator_model.py
│   ├── industrial_line_engine.py
│   ├── plc_controller.py
│   └── experiment_runner.py
└── presentation/
    ├── cli.py
    ├── qt_industrial_simulator.py
    └── game_pygame.py
```

### 13.1. Domínio

O domínio define os dados essenciais do problema:

- `AmostraPeca`;
- `ResultadoVisao`;
- `ResultadoMassa`;
- `ResultadoInspecaoAutomatizada`;
- `ResultadoInspecaoHumana`;
- `LinhaResultadoComparativo`;
- `ConfiguracaoSimulacao`;
- `PerfilReferenciaVisual`.

Essas classes representam conceitos do experimento, não detalhes da interface.

### 13.2. Infraestrutura

A infraestrutura contém implementações técnicas:

- leitura e preparação do MVTec;
- geração de catálogo;
- leitura Unicode-safe de imagens com OpenCV;
- inspeção visual;
- cálculo de métricas;
- escrita de relatórios.

O módulo `src/infrastructure/io/opencv_io.py` existe para resolver um problema comum no Windows: `cv2.imread()` pode falhar em caminhos com caracteres especiais, como `4ª Semestre`. Por isso, o projeto usa `numpy.fromfile + cv2.imdecode` para leitura e `cv2.imencode + tofile` para escrita.

### 13.3. Simulação

A simulação contém a lógica temporal da esteira, postos humanos, filas, tempos, gargalos, CLP virtual e comparação final. A UI não decide a simulação; ela apenas desenha snapshots gerados pelo motor.

### 13.4. Apresentação

A apresentação usa Qt/PySide6. Ela renderiza slides, menu, simulação, Ladder e resultados finais.

---

## 14. Lógica da célula automatizada

A célula automatizada segue um fluxo industrial simplificado:

```text
entrada -> pesagem -> foto/OpenCV -> decisão -> saída
```

A peça entra na esteira da máquina, passa por uma etapa de pesagem, chega à câmera, é processada pelo OpenCV e segue para decisão final. A saída lógica depende da combinação de critérios.

### 14.1. Decisão física

A decisão física avalia a massa simulada da peça. Peças conformes tendem a ficar dentro da faixa nominal; peças não conformes têm maior probabilidade de massa fora da tolerância.

### 14.2. Decisão visual

A decisão visual avalia a imagem. O OpenCV calcula atributos geométricos e superficiais. O repertório supervisionado complementa a detecção quando o perfil treinado está disponível.

### 14.3. Decisão lógica

A decisão lógica combina os critérios:

```text
APROVADA = massa_ok AND geometria_ok AND integridade_ok
REPROVADA = NOT APROVADA
```

Quando a peça é reprovada, o motivo pode ser massa, furo, contorno, textura, risco, mancha, deformação ou decisão composta.

---

## 15. Pipeline OpenCV

O pipeline OpenCV está em:

```text
src/infrastructure/vision/opencv_vision_inspector.py
```

Ele executa o processamento real da imagem durante a simulação. A máquina não usa uma resposta visual “fingida”; ela chama o inspetor OpenCV no estágio correspondente.

### 15.1. Etapas principais

1. Leitura Unicode-safe da imagem.
2. Redimensionamento interno para processamento eficiente.
3. Conversão para grayscale.
4. Equalização/CLAHE e redução de ruído.
5. Geração de múltiplas máscaras candidatas.
6. Seleção da melhor máscara por plausibilidade geométrica.
7. Extração de contorno externo e furo interno.
8. Medição de atributos geométricos.
9. Medição de textura, borda, risco, mancha e cor local.
10. Cálculo do score clássico.
11. Cálculo do score multivariado.
12. Consulta ao repertório supervisionado, quando treinado.
13. Decisão visual final.

### 15.2. Atributos medidos

O objeto `AtributosGeometricos` registra:

- `area_externa`;
- `area_interna`;
- `razao_area_vazada`;
- `perimetro`;
- `circularidade`;
- `proporcao_caixa`;
- `centroide_x` e `centroide_y`;
- `media_intensidade`;
- `desvio_intensidade`;
- `quantidade_furos`;
- `largura_px` e `altura_px`;
- `diametro_equivalente_px`;
- `solidez`;
- `extensao`;
- `deformacao_contorno`;
- `densidade_bordas`;
- `contraste_local`;
- `assimetria_horizontal`;
- `score_textura`;
- `linearidade_riscos`;
- `razao_contorno_hull`;
- `escurecimento_local`;
- `cauda_escura`;
- `anomalia_setorial`;
- `mancha_local`;
- `risco_local`;
- `anomalia_cor_local`;
- `cauda_cor`.

### 15.3. OpenCV clássico vs repertório supervisionado

O OpenCV clássico é explicável: ele mede atributos e compara com faixas calibradas. O repertório supervisionado é mais forte para a apresentação porque usa exemplos rotulados do catálogo fechado.

A interpretação correta é:

```text
OpenCV clássico = baseline técnico explicável.
OpenCV + repertório supervisionado = modo final do simulador para catálogo conhecido.
```

O repertório supervisionado não deve ser apresentado como generalização industrial universal. Ele representa uma célula que foi treinada com a família de peças e defeitos esperados para a demonstração.

---

## 16. Modelo humano

O modelo humano está em:

```text
src/simulation/human_operator_model.py
```

Ele representa operadores capazes, mas sujeitos a variação. A intenção não é desvalorizar operadores humanos, mas comparar naturezas diferentes de inspeção.

### 16.1. Variáveis humanas modeladas

- habilidade visual;
- habilidade métrica;
- resistência ao cansaço;
- probabilidade de distração;
- probabilidade de dúvida;
- sensibilidade a defeitos sutis;
- taxa de fadiga por peça;
- recuperação parcial em ociosidade.

### 16.2. Competência configurável

O projeto permite configurar:

```text
media
alta
elite
```

No fluxo recomendado, usa-se:

```powershell
--competencia alta
```

### 16.3. Número de operadores

A bancada humana pode ter de 1 a 9 operadores:

```powershell
--humanos 9
```

A interface distribui os operadores visualmente em esteiras/baias dentro do mesmo quadro.

---

## 17. CLP virtual e Ladder

O CLP virtual está em:

```text
src/simulation/plc_controller.py
```

A classe `PlcTags` define os sinais lógicos da célula. A classe `PlcController` mantém duas versões das tags:

| Campo | Função |
|---|---|
| `tags` | sinais reais instantâneos usados pela lógica |
| `visible` | sinais com retenção curta para visualização Ladder |

A retenção visual existe porque alguns pulsos são muito rápidos. Sem retenção, o espectador não conseguiria perceber o sinal piscando.

### 17.1. Tags da automação

```text
S_ENTRADA
S_PESO_POS
T_PESAGEM_DN
MASSA_OK
MASSA_NG
Q_MOTOR
Q_CAMERA_TRIGGER
VISION_BUSY
VISION_DONE
VISION_OK
VISION_NG
Q_REJEITA
Q_APROVA
FALHA_VISAO
PECA_FINALIZADA
```

### 17.2. Tags da bancada humana

```text
H_FILA_HUMANA
H_POSTO_LIVRE
H_POSTO_OCUPADO
H_PECA_CHEGANDO
H_ANALISANDO
H_DECISAO
H_DECISAO_OK
H_DECISAO_NG
H_FADIGA_ALTA
H_PAUSA_RECUPERACAO
```

---

## 18. Interface Qt e modo apresentação

A interface está em:

```text
src/presentation/qt_industrial_simulator.py
```

Ela foi desenhada para funcionar como apresentação e como simulação. Antes de iniciar a simulação, o sistema mostra slides curtos explicando o problema, a célula proposta, os sinais CLP/Ladder, o pipeline OpenCV e o modelo humano.

### 18.1. Ordem dos slides

1. Roteiro da apresentação.
2. Por que automatizar.
3. Célula proposta.
4. CLP e Ladder.
5. Visão computacional.
6. Bancada humana.
7. Menu de configuração.
8. Simulação.
9. Tela final de resultados.

### 18.2. Modos visuais

Durante a simulação, a interface pode mostrar:

- fluxo da máquina;
- fluxo humano;
- scores;
- imagem da peça atual;
- Ladder da automação;
- Ladder humano;
- tela final com métricas.

---

## 19. Arquivos de saída e métricas

O ensaio em lote gera uma pasta com arquivos técnicos. Exemplo:

```text
data/results/ensaio_500/
├── configuracao_execucao.json
├── eventos.jsonl
├── manifest_usado.csv
├── matriz_confusao.csv
├── metricas_agregadas.json
├── perfil_visual_calibrado.json
├── relatorio_resultados.md
├── resultados_peca_a_peca.csv
├── resumo_gargalos.csv
└── resumo_operadores.csv
```

### 19.1. Métricas principais

| Métrica | Significado |
|---|---|
| `total` | número total de peças processadas |
| `sucesso` | decisões corretas |
| `falsas_aprovacoes` | peças não conformes aprovadas indevidamente |
| `falsas_rejeicoes` | peças conformes rejeitadas indevidamente |
| `acuracia` | proporção total de acertos |
| `precisao` | confiabilidade das reprovações quando o sistema reprova |
| `recall` | capacidade de capturar peças não conformes |
| `f1_score` | média harmônica entre precisão e recall |
| `pecas_min` | produtividade estimada por minuto |
| `pecas_h` | produtividade estimada por hora |
| `tempo_medio_s` | tempo médio por peça |
| `tempo_p95_s` | percentil 95 de tempo |
| `utilizacao_maquina` | fração de ocupação da automação |
| `utilizacao_humanos` | fração de ocupação humana |
| `wip_medio` | peças em processo médio |
| `gargalo_principal` | principal fator limitante |
| `custo_composto` | penalização ponderada de falsas aprovações/rejeições |

### 19.2. Matriz de confusão

No projeto, a classe positiva é `nao_conforme`.

| Termo | Interpretação |
|---|---|
| VP | peça não conforme reprovada corretamente |
| VN | peça conforme aprovada corretamente |
| FP | peça conforme reprovada indevidamente, isto é, falsa rejeição |
| FN | peça não conforme aprovada indevidamente, isto é, falsa aprovação |

A falsa aprovação é o erro mais crítico em inspeção de qualidade, porque libera defeito como aprovado.

---

## 20. Interpretação científica dos resultados

A interpretação do projeto deve separar três níveis.

Primeiro, o desempenho do OpenCV clássico. Esse desempenho é relevante porque mostra a capacidade de regras interpretáveis: segmentação, contorno, furo, área, textura e limiares. Ele pode não atingir 100% em defeitos sutis, e isso é uma limitação esperada em visão clássica.

Segundo, o desempenho do perfil final com repertório supervisionado. Esse modo representa uma célula treinada com o catálogo esperado. Quando o catálogo é fechado e o repertório visual foi treinado, o sistema tende a alcançar acurácia muito alta, porque reconhece os padrões de defeito e conformidade previstos.

Terceiro, o desempenho da célula integrada. A decisão final da máquina não depende apenas da imagem. Ela também usa massa simulada e decisão lógica. Isso é importante porque uma peça pode estar visualmente aceitável e falhar por massa, ou ter massa aceitável e falhar por superfície.

A conclusão científica recomendada é:

> O simulador demonstra que uma célula automatizada pode integrar pesagem, visão computacional e lógica de controle para executar inspeção de peças em esteira com rastreabilidade e alta produtividade. O OpenCV clássico fornece uma base explicável de segmentação e medição, enquanto o repertório supervisionado melhora o desempenho em um catálogo conhecido. A comparação com operadores humanos parametrizados permite discutir produtividade, variabilidade, fadiga e erros de inspeção sem afirmar equivalência direta com uma fábrica real.

---

## 21. Limitações metodológicas

O projeto possui limitações que devem ser explicitadas no relatório.

A massa é simulada. Portanto, ela representa comportamento de um sensor idealizado, não uma célula física calibrada.

O CLP é virtual. Ele representa tags e lógica Ladder, mas não executa em hardware industrial.

O modelo humano é parametrizado. Ele não substitui dados experimentais coletados com operadores reais.

O repertório supervisionado do OpenCV é válido para o catálogo treinado. Ele não deve ser apresentado como generalização universal para qualquer peça, iluminação ou defeito novo.

As imagens sintéticas ajudam a testar robustez, mas não substituem aquisição física real com câmera, iluminação, posicionamento e gabarito experimental.

---

## 22. Solução de problemas

### 22.1. `ModuleNotFoundError`

Reinstale dependências e confirme que está na raiz do projeto:

```powershell
.\venv\Scripts\activate
pip install -r requirements.txt
python -m pytest -q
```

### 22.2. OpenCV não lê imagens no Windows

Se o caminho tiver acentos, espaços ou caracteres como `ª`, versões do OpenCV podem falhar com `cv2.imread`. O projeto usa funções seguras em:

```text
src/infrastructure/io/opencv_io.py
```

Essas funções leem com `numpy.fromfile + cv2.imdecode` e escrevem com `cv2.imencode + tofile`.

### 22.3. Executável abre e treina novamente toda vez

Verifique se existem:

```text
data/processed/catalogo_simulacao/manifest.csv
data/results/treinamento_opencv/perfil_visual_calibrado.json
data/results/.primeira_execucao_ok.json
```

Se esses arquivos estiverem ausentes, a preparação inicial será executada novamente.

### 22.4. A tela Qt não abre

Teste com console:

```powershell
python scripts/build_executavel.py --modo pyinstaller --nome A3_Inspecao_OpenCV --incluir-dados --console
```

Se aparecer erro de plugin Qt, atualize dependências:

```powershell
pip install --upgrade PySide6 pyinstaller
```

### 22.5. Métricas diferentes entre execuções

Use sempre a mesma seed:

```powershell
--semente 42
```

E limpe o catálogo antes de recriar:

```powershell
python main.py limpar-gerados --dataset data/raw/mvtec/metal_nut --catalogo data/processed/catalogo_simulacao
```

---

## 23. Referências

KEYENCE. *Vision Systems*. KEYENCE America. Disponível em: https://www.keyence.com/products/vision/vision-sys/. Acesso em: 20 maio 2026.

KEYENCE. *Presence/Absence: Selecting a Vision System*. KEYENCE America. Disponível em: https://www.keyence.com/ss/products/vision/visionbasics/basic/presence/. Acesso em: 20 maio 2026.

KEYENCE. *Dimensional Measurement: Selecting a Vision System*. KEYENCE America. Disponível em: https://www.keyence.com/ss/products/vision/visionbasics/basic/dimension/. Acesso em: 20 maio 2026.

MVTEC SOFTWARE GMBH. *MVTec AD: The MVTec Anomaly Detection Dataset*. MVTec Research & Teaching. Disponível em: https://www.mvtec.com/company/research/datasets/mvtec-ad. Acesso em: 20 maio 2026.

OPENCV. *Image Thresholding*. OpenCV Documentation. Disponível em: https://docs.opencv.org/4.x/d7/d4d/tutorial_py_thresholding.html. Acesso em: 20 maio 2026.

OPENCV. *Contour Features*. OpenCV Documentation. Disponível em: https://docs.opencv.org/4.x/dd/d49/tutorial_py_contour_features.html. Acesso em: 20 maio 2026.

OPENCV. *Contour Properties*. OpenCV-Python Tutorials. Disponível em: https://opencv24-python-tutorials.readthedocs.io/en/latest/py_tutorials/py_imgproc/py_contours/py_contour_properties/py_contour_properties.html. Acesso em: 20 maio 2026.

PLCOPEN. *IEC 61131-3: Programming Languages*. PLCopen Standards. Disponível em: https://www.plcopen.org/standards/logic/iec-61131-3/. Acesso em: 20 maio 2026.

QT. *Qt for Python & PyInstaller*. Qt Documentation. Disponível em: https://doc.qt.io/qtforpython-6/deployment/deployment-pyinstaller.html. Acesso em: 20 maio 2026.

PYINSTALLER. *Using PyInstaller*. PyInstaller Documentation. Disponível em: https://pyinstaller.org/en/stable/usage.html. Acesso em: 20 maio 2026.

---

## Licença e uso acadêmico

Este projeto foi organizado para fins acadêmicos e demonstrativos. Resultados de simulação devem ser interpretados como evidência de comportamento do modelo virtual, não como certificação industrial. Para uso real em fábrica, seria necessário validar câmera, iluminação, sensor de massa, CLP físico, condições de processo e operadores reais.
