# Simulador Industrial A3 — Qt + OpenCV Real

Projeto acadêmico de simulação de uma célula industrial de inspeção de peças em esteira. O sistema compara uma automação baseada em visão computacional OpenCV com uma bancada humana parametrizada, usando a mesma fila de peças, a mesma sequência de imagens e os mesmos critérios de classe esperada.

A proposta é servir como material de relatório técnico e apresentação prática para um trabalho de faculdade: a interface mostra o fluxo físico da célula, o modo Ladder mostra sinais lógicos de controle, e os relatórios exportados registram os resultados quantitativos.

## Sumário

1. [Objetivo do projeto](#1-objetivo-do-projeto)
2. [Visão geral da célula simulada](#2-visão-geral-da-célula-simulada)
3. [Arquitetura do software](#3-arquitetura-do-software)
4. [Instalação](#4-instalação)
5. [Uso rápido](#5-uso-rápido)
6. [Uso com fonte real MVTec AD](#6-uso-com-fonte-real-mvtec-ad)
7. [Catálogo de simulação e geração de imagens](#7-catálogo-de-simulação-e-geração-de-imagens)
8. [Treinamento e calibração do OpenCV](#8-treinamento-e-calibração-do-opencv)
9. [Modelo humano](#9-modelo-humano)
10. [Interface Qt e modo Ladder](#10-interface-qt-e-modo-ladder)
11. [Métricas e relatórios](#11-métricas-e-relatórios)
12. [Limitações técnicas](#12-limitações-técnicas)
13. [Estrutura de pastas](#13-estrutura-de-pastas)
14. [Comandos úteis](#14-comandos-úteis)

## 1. Objetivo do projeto

O objetivo é simular uma inspeção industrial plausível, sem afirmar que o ambiente virtual substitui uma bancada física real. A célula automatizada inspeciona peças metálicas perfuradas, como a categoria `metal_nut`, avaliando massa, forma, furo, textura, risco, deformação e decisão final.

A comparação central é entre dois fluxos:

```text
automação = esteira + pesagem simulada + fotografia + OpenCV real + decisão lógica
humanos   = esteira + posto humano livre + análise visual/metrológica simulada + decisão humana
```

A regra final da máquina é deliberadamente explícita:

```text
aprovada = massa_ok AND geometria_ok AND integridade_ok
```

Essa estrutura facilita explicar o sistema no relatório, pois cada erro pode ser rastreado: massa fora da faixa, falha geométrica, furo não detectado, textura anômala, deformação ou decisão humana incorreta.

## 2. Visão geral da célula simulada

A automação possui até três linhas paralelas. Cada linha trabalha em pipeline: uma peça pode estar na pesagem enquanto outra está em fotografia/OpenCV e outra já segue para decisão. O envio de peças usa cadência fixa; quando há gargalo, as peças acumulam em fila, em vez de a simulação acelerar artificialmente.

A bancada humana possui de 1 a 9 operadores. Os operadores recebem peças pela esteira, analisam a peça durante um tempo variável e retornam uma decisão de aprovação ou reprovação. O sistema não representa humanos como incapazes; ele modela fadiga, dúvida, distração e experiência como variáveis moderadas, úteis para demonstrar diferença entre repetibilidade automatizada e inspeção manual.

A interface possui duas visualizações:

```text
Processo físico: esteiras, peças, operadores, scores e imagens.
Ladder/CLP: contatos e bobinas virtuais de automação e bancada humana.
```

## 3. Arquitetura do software

O código foi organizado por camadas para manter separação entre domínio, infraestrutura, simulação e apresentação.

```text
src/
├── domain/          Entidades, enumerações e objetos de valor
├── interfaces/      Contratos abstratos para sensores, inspetores e repositórios
├── infrastructure/  OpenCV, dataset, massa simulada, métricas e relatórios
├── simulation/      Célula automatizada, motor de simulação e modelo humano
├── application/     Fábrica de montagem da simulação
└── presentation/    CLI e interface Qt industrial
```

A interface Qt não contém a lógica de decisão da máquina. Ela apenas renderiza a simulação, chama o motor temporal e mostra os estados do processo. A inspeção visual fica em `OpenCVVisionInspector`, e a decisão final da máquina fica em `AutomatedInspectionCell`.

## 4. Instalação

Crie e ative um ambiente virtual:

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# Linux/macOS
source .venv/bin/activate
```

Instale as dependências:

```bash
pip install -r requirements.txt
```

As dependências principais são:

```text
opencv-python  processamento de imagens
numpy          cálculo numérico
pandas         organização de resultados
PySide6        interface Qt
pytest         testes automatizados
```

## 5. Uso rápido

Gere uma base demonstrativa local:

```bash
python main.py demo
```

Execute uma simulação por terminal:

```bash
python main.py simular --limite 40
```

Abra a interface visual:

```bash
python main.py game --limite 120 --humanos 9 --maquinas 3
```

Para rodar uma simulação maior em tempo acelerado:

```bash
python main.py game --limite 500 --humanos 9 --maquinas 3 --tempo 2.0
```

Controles da interface:

```text
F11       alterna tela cheia
ESPAÇO    pausa/continua
L         alterna entre processo físico e Ladder
R         retorna ao menu
ESC       sai ou retorna ao menu
```

## 6. Uso com fonte real MVTec AD

O projeto não redistribui o dataset MVTec AD. Para usar imagens reais, baixe a categoria `metal_nut` pela fonte oficial e prepare a pasta local:

```bash
python main.py fonte-real
python main.py preparar-mvtec --origem CAMINHO_DO_DATASET --destino data/raw/mvtec --categoria metal_nut
```

A estrutura esperada é:

```text
data/raw/mvtec/metal_nut/
├── train/
│   └── good/
└── test/
    ├── good/
    ├── bent/
    ├── color/
    ├── flip/
    ├── scratch/
    └── ...
```

## 7. Catálogo de simulação e geração de imagens

O catálogo é a fila oficial usada na simulação. Ele contém imagens, classe esperada, tipo de defeito, massa simulada, dificuldade visual, status e origem.

Crie um catálogo novo:

```bash
python main.py preparar-catalogo --dataset data/raw/mvtec/metal_nut --destino data/processed/catalogo_simulacao --total 120 --taxa-defeito 0.28
```

Regere o catálogo limpando o anterior:

```bash
python main.py regenerar-catalogo --dataset data/raw/mvtec/metal_nut --destino data/processed/catalogo_simulacao --total 500 --taxa-defeito 0.28
```

Limpe imagens geradas:

```bash
python main.py limpar-gerados --dataset data/raw/mvtec/metal_nut --catalogo data/processed/catalogo_simulacao
```

A geração sintética utiliza máscara da região material da peça. O objetivo é evitar defeitos artificiais no fundo ou no furo central da porca. Os riscos são desenhados como sulcos escuros com bordas claras discretas; manchas e opacidade alteram textura/contraste; deformações produzem sombra local e alteração de contorno visual.

## 8. Treinamento e calibração do OpenCV

O OpenCV é calibrado com peças conformes. A calibração extrai atributos de referência e cria limites robustos usando mediana, desvio absoluto mediano e desvio padrão. Durante a inspeção, cada nova imagem é processada de fato no estágio de câmera da simulação.

O pipeline visual executa:

```text
1. leitura da imagem
2. conversão para grayscale
3. equalização local por CLAHE
4. segmentações candidatas: Otsu, Triangle e thresholds adaptativos
5. limpeza morfológica com abertura/fechamento
6. seleção da melhor máscara
7. contornos, furo, casco convexo e bounding box
8. extração de área, perímetro, circularidade, solidez, extensão e deformação
9. análise superficial sem o furo central
10. score final ponderado e decisão visual
```

Atributos mais relevantes:

```text
area_externa              tamanho aparente da peça
razao_area_vazada         proporção do furo central
circularidade             regularidade do contorno
solidez                   razão entre área do contorno e casco convexo
extensao                  ocupação do bounding box
largura_px / altura_px    dimensão metrológica aproximada
deformacao_contorno       deformação global calculada por forma e hull
densidade_bordas          bordas internas no material
contraste_local           variação local da superfície
linearidade_riscos        presença provável de riscos lineares
score_textura             textura residual em grayscale
```

Fluxo rápido para treinar melhor:

```bash
python main.py preparar-mvtec --origem CAMINHO_DO_DATASET --destino data/raw/mvtec --categoria metal_nut
python main.py regenerar-catalogo --dataset data/raw/mvtec/metal_nut --destino data/processed/catalogo_simulacao --total 500
python main.py simular --dataset data/processed/catalogo_simulacao --limite 500
```

Depois revise:

```text
data/results/perfil_visual_calibrado.json
data/results/resultados_comparativos.csv
data/results/relatorio_resultados.md
```

Se a máquina aprovar muitos defeitos, reduza `limiar_score_anomalia` ou aumente o peso de textura/deformação. Se reprovar muitas peças boas, amplie a base conforme de calibração e verifique se imagens defeituosas não entraram no treino.

## 9. Modelo humano

O modelo humano usa operadores capazes e heterogêneos. A decisão humana depende de habilidade visual, habilidade metrológica, resistência ao cansaço, dificuldade do defeito, dúvida, distração breve e fadiga acumulada.

A fadiga cresce por peça processada e pode diminuir quando o operador fica ocioso. A recuperação ocorre em eventos discretos, não continuamente, para representar pausas curtas de atenção. A experiência reduz o acúmulo de fadiga e melhora a sensibilidade a defeitos sutis.

O tempo humano é composto por:

```text
tempo de massa + tempo geométrico + tempo visual
```

Esse tempo é multiplicado por dificuldade, fadiga e estado operacional. O operador pode estar focado, em dúvida, distraído ou cansado. A cor do operador na interface indica esse estado.

## 10. Interface Qt e modo Ladder

A interface principal usa Qt/PySide6. O desenho é feito com `QPainter`, e o ciclo temporal usa `QTimer`. Isso permite melhor uso de tela cheia, textos mais nítidos, redimensionamento e visualização vetorial.

O modo processo mostra:

```text
lado esquerdo   automação OpenCV
lado direito    bancada humana
parte superior  imagem atual e scores
parte central   esteiras e peças em fluxo
```

O modo Ladder separa os CLPs virtuais:

```text
CLP AUTOMAÇÃO / OpenCV
CLP BANCADA HUMANA
```

Os contatos verdes indicam sinais verdadeiros. Pulsos curtos são mantidos por alguns frames para que sejam visíveis durante a apresentação.

## 11. Métricas e relatórios

A simulação calcula:

```text
total de peças
sucessos
aprovações erradas
reprovações erradas
peças/min
peças/h
percentual de sucesso
acurácia
precisão
recall
F1-score
tempo médio
```

Saídas principais:

```text
data/results/resultados_comparativos.csv
data/results/relatorio_resultados.md
data/results/perfil_visual_calibrado.json
```

## 12. Limitações técnicas

A simulação não é uma bancada industrial física. A massa é simulada, a esteira é virtual e os humanos são modelos probabilísticos. O OpenCV, porém, é executado de verdade sobre as imagens, e o comportamento da máquina não é decidido por rótulo oculto. O rótulo é usado para avaliação de acerto, não para a decisão visual.

O projeto é adequado para estudo, demonstração e relatório técnico, mas uma aplicação industrial real exigiria câmera física, iluminação controlada, sincronismo com CLP real, validação metrológica, amostras de produção e análise de segurança.

## 13. Estrutura de pastas

```text
simulador_inspecao_a3/
├── data/
│   ├── raw/                 imagens originais ou demo
│   ├── processed/           catálogos e imagens geradas
│   └── results/             CSV, Markdown e perfil calibrado
├── src/
│   ├── application/         montagem da simulação
│   ├── domain/              entidades e configuração
│   ├── infrastructure/      OpenCV, dataset, massa, relatórios
│   ├── interfaces/          contratos abstratos
│   ├── presentation/        CLI e interface Qt
│   └── simulation/          célula automatizada e humanos
├── tests/                   testes automatizados
├── main.py                  ponto de entrada
└── requirements.txt         dependências
```

## 14. Comandos úteis

```bash
# Testes
python -m pytest -q

# Base demo
python main.py demo

# Simulação por terminal
python main.py simular --limite 80

# Interface Qt
python main.py game --limite 500 --humanos 9 --maquinas 3 --tempo 2.0

# Preparar MVTec real
python main.py preparar-mvtec --origem CAMINHO_DO_DATASET --destino data/raw/mvtec --categoria metal_nut

# Criar catálogo
python main.py preparar-catalogo --dataset data/raw/mvtec/metal_nut --destino data/processed/catalogo_simulacao --total 500

# Limpar e regenerar catálogo
python main.py limpar-gerados --dataset data/raw/mvtec/metal_nut --catalogo data/processed/catalogo_simulacao
python main.py regenerar-catalogo --dataset data/raw/mvtec/metal_nut --destino data/processed/catalogo_simulacao --total 500
```
