# Alimentação e melhoria do simulador OpenCV

Este documento explica como evoluir o código e como alimentar o pipeline OpenCV com imagens para melhorar o desempenho da inspeção visual.

## 1. Como melhorar o código e a lógica

A melhoria do simulador deve ser feita por módulos. Evite alterar tudo em um único arquivo. A arquitetura foi criada para permitir evolução progressiva.

### 1.1. Melhorar o domínio

O domínio está em `src/domain/`. Ele contém entidades como `AmostraPeca`, `ResultadoVisao`, `ResultadoMassa` e `ResultadoInspecaoAutomatizada`. Antes de adicionar lógica nova, verifique se ela representa um dado do problema ou um comportamento técnico.

Se for dado do problema, adicione no domínio. Exemplo: incluir `temperatura_ambiente`, `velocidade_esteira` ou `nivel_iluminacao` como atributos da simulação.

Se for comportamento técnico, não coloque no domínio. Exemplo: segmentar imagem, calcular métrica ou exportar CSV deve ficar em infraestrutura ou aplicação.

### 1.2. Melhorar a inspeção visual

O pipeline atual está em:

```text
src/infrastructure/vision/opencv_vision_inspector.py
```

Ele executa leitura da imagem, conversão para cinza, limiarização de Otsu, operações morfológicas, contornos, cálculo de área, perímetro, centroide, circularidade e razão de área vazada.

Para melhorar a lógica, teste progressivamente:

1. Trocar ou comparar limiarização de Otsu com limiarização adaptativa.
2. Aplicar equalização de histograma quando houver variação de brilho.
3. Criar máscara por intervalo de cor se o fundo for controlado.
4. Separar análise geométrica e análise superficial em classes diferentes.
5. Salvar imagens intermediárias: cinza, máscara, contorno e decisão final.
6. Criar um `DebugVisionReportWriter` para gerar imagens anotadas.

A regra principal é não misturar calibração, inspeção e relatório visual na mesma classe. Se uma função crescer demais, divida em outro serviço.

### 1.3. Melhorar o modelo humano

O modelo humano está em:

```text
src/simulation/human_operator_model.py
```

Os humanos foram modelados como operadores capazes. As diferenças de desempenho vêm de variáveis esperadas em tarefas repetitivas: fadiga, distração, dúvida, dificuldade do defeito e variação natural do tempo de análise.

Para melhorar o modelo:

1. Ajuste os valores de `ParametrosHumanos` em `src/application/factory.py`.
2. Crie perfis diferentes: operador experiente, operador intermediário e operador cansado.
3. Faça a fadiga crescer conforme o número de peças processadas.
4. Insira pausas programadas para recuperação parcial.
5. Diferencie defeitos óbvios e defeitos sutis.
6. Se possível, realize ensaio com pessoas reais e use o tempo médio observado como parâmetro.

Nunca escreva no relatório que o modelo humano representa operadores reais se os parâmetros forem hipotéticos. Use a expressão “modelo humano parametrizado”.

### 1.4. Melhorar as métricas

As métricas estão em:

```text
src/infrastructure/metrics/basic_metrics_calculator.py
```

Atualmente são calculadas acurácia, precisão, recall, F1-score, falsas aprovações, falsas rejeições, tempo médio e produtividade.

Para melhorar:

1. Adicione desvio padrão do tempo.
2. Calcule matriz de confusão por tipo de defeito.
3. Separe erros de massa, geometria e integridade visual.
4. Gere gráficos de barras e curvas temporais.
5. Crie um relatório automático com figuras para inserir no relatório acadêmico.

## 2. Como alimentar o OpenCV com imagens

O OpenCV não é “treinado” como uma rede neural nesta versão. O termo correto é calibrar o pipeline. A calibração consiste em usar imagens conformes para definir faixas de referência.

## 2.1. Estrutura recomendada das imagens

Use a estrutura da base MVTec AD:

```text
data/raw/mvtec/metal_nut/
├── train/
│   └── good/
│       ├── 000.png
│       ├── 001.png
│       └── ...
└── test/
    ├── good/
    │   ├── 000.png
    │   └── ...
    ├── scratch/
    ├── bent/
    ├── color/
    └── ...
```

O diretório `train/good` deve conter apenas peças conformes. O diretório `test/good` contém peças conformes usadas para teste. Os demais diretórios dentro de `test/` representam defeitos.

## 2.2. Etapas de alimentação

Primeiro, baixe e extraia o MVTec AD. Depois, copie a pasta da categoria `metal_nut` para:

```text
data/raw/mvtec/metal_nut
```

Depois execute:

```bash
python main.py simular --dataset data/raw/mvtec/metal_nut --limite 80
```

O simulador irá:

1. Ler as imagens.
2. Separar imagens conformes e defeituosas.
3. Calibrar o perfil visual usando imagens conformes.
4. Inspecionar as imagens de teste.
5. Simular massa.
6. Comparar máquina e humanos.
7. Exportar resultados em CSV e Markdown.

## 2.3. Como melhorar a performance do OpenCV

A performance melhora quando a captura é padronizada. Mesmo usando dataset público, pense como se fosse uma bancada real.

Controle os seguintes fatores:

- Fundo com contraste em relação à peça.
- Iluminação uniforme.
- Câmera perpendicular à peça.
- Distância fixa entre câmera e objeto.
- Resolução constante.
- Peças centralizadas sempre que possível.
- Separação clara entre imagens conformes e defeituosas.

No código, monitore estes atributos:

- `area_externa`
- `area_interna`
- `razao_area_vazada`
- `perimetro`
- `circularidade`
- `proporcao_caixa`
- `media_intensidade`
- `desvio_intensidade`
- `quantidade_furos`

Se muitos falsos positivos ocorrerem, os limites estão rígidos demais. Se muitas peças defeituosas forem aprovadas, os limites estão frouxos demais ou os atributos não capturam o defeito.

## 2.4. Como adicionar imagens próprias

Para adicionar imagens próprias, crie uma nova pasta seguindo o mesmo padrão:

```text
data/raw/minha_bancada/metal_nut/
├── train/good/
└── test/
    ├── good/
    ├── risco/
    ├── mancha/
    └── deformacao/
```

Depois rode:

```bash
python main.py simular --dataset data/raw/minha_bancada/metal_nut --limite 100
```

A vantagem de manter o padrão de pastas é que o repositório `MVTecRepository` continuará funcionando sem alterações.

## 2.5. Como documentar resultados para o relatório

Após rodar a simulação, use estes arquivos:

```text
data/results/resultados_comparativos.csv
data/results/relatorio_resultados.md
data/results/perfil_visual_calibrado.json
```

No relatório, descreva:

1. Quantas peças foram processadas.
2. Quantas eram conformes e não conformes.
3. Acurácia da máquina.
4. Acurácia dos humanos modelados.
5. Falsas aprovações.
6. Falsas rejeições.
7. Tempo médio por peça.
8. Produtividade estimada.
9. Principais causas de erro.

A falsa aprovação deve receber atenção especial porque representa peça defeituosa liberada como aprovada.

## 7. Novos comandos de preparação automática do MVTec

Para reduzir trabalho manual, o simulador passou a incluir um preparador de dataset. Se você tiver uma pasta extraída do MVTec AD, um arquivo `.zip`, `.tar`, `.tar.gz`, `.tgz` ou `.tar.xz`, execute:

```bash
python main.py preparar-mvtec --origem CAMINHO_DO_ARQUIVO_OU_PASTA --destino data/raw/mvtec --categoria metal_nut
```

O script procura a pasta da categoria, valida se existem subpastas `train` e `test` e copia o conteúdo para o caminho esperado pelo simulador:

```text
data/raw/mvtec/metal_nut/
├── train/good
└── test/<classes de defeito>
```

## 8. Aumento controlado de imagens

Depois de preparar ou gerar a base demo, é possível criar variações para testar a robustez do OpenCV:

```bash
python main.py aumentar-dataset --dataset data/raw/mvtec/metal_nut --variantes 3
```

Esse comando cria pastas como `scratch_aug`, `good_aug`, `risco_aug` ou equivalentes, preservando a estrutura da base. As imagens aumentadas recebem pequenas variações de rotação, escala, deslocamento, desfoque, ruído, brilho, contraste e resolução. Essas variações ajudam a responder perguntas importantes do relatório: o algoritmo continua detectando a peça se a câmera perder nitidez? A limiarização continua separando peça e fundo se houver variação de iluminação? A classificação muda quando a orientação da peça varia alguns graus?

Para incluir também imagens de treino no aumento, use:

```bash
python main.py aumentar-dataset --dataset data/raw/mvtec/metal_nut --variantes 2 --incluir-treino
```

Use essa opção com cuidado. Aumentar imagens de treino pode tornar o perfil visual mais tolerante, mas também pode ampliar demais as faixas de referência e reduzir sensibilidade a defeitos pequenos. Para relatório técnico, registre sempre se as imagens aumentadas foram usadas apenas em teste ou também na calibração.

## 9. Estratégia prática para melhorar o OpenCV

O caminho mais seguro é trabalhar em ciclos. Primeiro, rode a simulação com a base original e observe o relatório. Depois, verifique os casos em que a máquina errou. Se houver muitas falsas rejeições, os limites geométricos podem estar rígidos demais. Se houver muitas falsas aprovações, os limites estão permissivos ou o score de anomalia está pouco sensível. Em seguida, gere variações com `aumentar-dataset` e rode novamente. O objetivo não é apenas aumentar acurácia, mas obter estabilidade entre imagens limpas, imagens degradadas e defeitos sutis.

Uma rotina recomendada é:

```bash
python main.py demo
python main.py simular --limite 40 --dificuldade medio
python main.py aumentar-dataset --dataset data/raw/mvtec/metal_nut --variantes 2
python main.py simular --limite 100 --dificuldade dificil
python main.py game --limite 40 --dificuldade medio --competencia alta
```

Ao final, compare `data/results/relatorio_resultados.md` e `data/results/resultados_comparativos.csv`. O CSV permite analisar peça por peça e identificar se o problema está na massa simulada, na geometria, na integridade visual ou no modelo humano.

## Configuração visual e catálogo pela interface

A tela inicial do `game` concentra os parâmetros operacionais da simulação. Nela podem ser ajustados: número de peças, quantidade de humanos, quantidade de esteiras da máquina, dificuldade, competência humana, intervalo inicial de envio, taxa de defeito sintético e geração automática de catálogo. Quando a opção de gerar catálogo está ativa, o simulador tenta criar uma fila processada antes de iniciar, usando a pasta informada em `--dataset` como fonte.

Para uma execução recomendada, prepare primeiro a base real ou demo e depois gere o catálogo:

```bash
python main.py demo
python main.py preparar-catalogo --dataset data/raw/mvtec/metal_nut --destino data/processed/catalogo_simulacao --total 120
python main.py game --dataset data/processed/catalogo_simulacao --humanos 9 --maquinas 2
```

## Melhorias de realismo nas imagens

As variações de imagem agora usam uma máscara da região material da peça antes de aplicar defeitos sintéticos. Isso reduz casos em que riscos ou manchas aparecem no fundo ou no furo central, onde não existe material para ser riscado. A degradação visual continua incluindo rotação, perspectiva leve, perda de resolução, desfoque, ruído e mudança de iluminação.

## Medições do OpenCV

O OpenCV passou a medir tamanho e deformação de forma mais explícita. Além de área, perímetro e circularidade, o pipeline extrai largura, altura, diâmetro equivalente, solidez, extensão, deformação de contorno, densidade de bordas, contraste local e assimetria. Esses atributos permitem demonstrar que a automação não apenas decide mais rápido, mas também extrai dados metrológicos repetíveis que um humano não mede visualmente com a mesma granularidade durante uma inspeção rápida.
