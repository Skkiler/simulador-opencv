# Simulador de Inspeção Visual em Esteira — Projeto A3

Este repositório contém a implementação inicial do simulador descrito no relatório **“Simulação e Proposta de Célula Automatizada — Inspeção Visual em Esteira por Visão Computacional”**. O projeto modela uma célula automatizada capaz de inspecionar peças metálicas perfuradas em uma esteira, combinando visão computacional em OpenCV, massa simulada, lógica de controle e comparação com operadores humanos modelados.

A peça de referência adotada é a categoria `metal_nut` da base MVTec AD. Essa escolha segue o relatório porque a base oferece imagens industriais organizadas em amostras normais e anômalas, adequadas à validação inicial de uma inspeção visual. O projeto também inclui uma base sintética demonstrativa para permitir execução imediata sem baixar o dataset real.

## 1. Objetivo técnico

O objetivo do simulador é representar, de forma controlada, o ciclo de uma célula de inspeção composta por entrada da peça, transporte, pesagem simulada, captura de imagem, inspeção visual, decisão lógica e rejeição. A simulação permite comparar dois modos de inspeção:

- **Modelo automatizado**, baseado em OpenCV, massa simulada e regra determinística de aprovação.
- **Modelo humano**, baseado em operadores capazes, mas sujeitos a fadiga, distração, dúvida e variação de tempo.

A decisão automatizada segue a regra:

```text
aprovada = massa_ok AND geometria_ok AND integridade_ok
```

Uma peça é aprovada apenas quando todos os critérios são verdadeiros.

## 2. Arquitetura profissional e SOLID

O projeto foi estruturado para evitar código concentrado em um único arquivo. A arquitetura segue separação por camadas:

```text
src/
├── domain/          Entidades e objetos de valor do problema
├── interfaces/      Contratos abstratos para repositórios, sensores, inspetores e relatórios
├── infrastructure/  Implementações concretas: OpenCV, dataset, sensores, métricas e exportação
├── simulation/      Motor de simulação, célula automatizada e modelo humano
├── application/     Fábricas e casos de uso
└── presentation/    CLI e interface game-like com Pygame
```

A aplicação dos princípios SOLID ocorre da seguinte forma:

- **Responsabilidade única:** cada classe tem uma função clara. O repositório lê imagens; o inspetor OpenCV processa imagens; o sensor de massa gera massa; a célula combina sinais; o modelo humano simula operadores; o relatório exporta resultados.
- **Aberto/fechado:** novos inspetores podem ser adicionados sem alterar o motor de simulação.
- **Substituição de Liskov:** qualquer classe que implemente a interface de inspetor pode ser usada pela célula.
- **Segregação de interfaces:** interfaces pequenas evitam dependências desnecessárias.
- **Inversão de dependência:** o motor depende de abstrações, não de classes concretas.

## 3. Instalação

Crie um ambiente virtual e instale as dependências:

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux/macOS
source .venv/bin/activate

pip install -r requirements.txt
```

## 4. Execução rápida com base demonstrativa

Gere a base sintética:

```bash
python main.py demo
```

Execute a simulação:

```bash
python main.py simular --limite 30
```

Abra a interface visual game-like:

```bash
python main.py game --limite 25
```

Controles da interface:

- `ESPAÇO`: pausa/continua.
- `SETA DIREITA`: avança uma peça.
- `R`: reinicia o placar visual.
- Fechar a janela encerra a apresentação.

## 5. Uso com MVTec AD real

Baixe a base MVTec AD pelo site oficial e organize a categoria `metal_nut` assim:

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

Depois execute:

```bash
python main.py simular --dataset data/raw/mvtec/metal_nut --limite 80
python main.py game --dataset data/raw/mvtec/metal_nut --limite 40
```

## 6. Saídas geradas

A simulação salva os resultados em `data/results/`:

```text
data/results/
├── resultados_comparativos.csv
├── relatorio_resultados.md
└── perfil_visual_calibrado.json
```

O CSV contém uma linha por peça, com classe real, tipo de defeito, massa simulada, decisão da máquina, decisão humana média, tempo da máquina, tempo humano médio, score de anomalia e acerto/erro.

O arquivo `relatorio_resultados.md` contém uma tabela resumida com acurácia, precisão, recall, F1-score, falsas aprovações, falsas rejeições, tempo médio e produtividade.

## 7. Interface visual para seminário

A interface Pygame foi criada para apresentação didática. O painel esquerdo mostra a célula automatizada, peça atual, esteira, estações de entrada, pesagem, visão e decisão. O painel direito mostra operadores humanos com status, confiança, tempo e decisão. A parte inferior apresenta placar comparativo entre máquina e humanos.

A interface não substitui o CSV técnico. Ela serve para seminário, visualização e explicação do processo.

## 8. Limitações desta versão inicial

Esta é uma versão inicial funcional. Ela ainda não representa todos os fenômenos físicos de uma esteira real. A massa é simulada, a lógica de visão é baseada em regras, e o modelo humano é parametrizado. A proposta é fornecer uma base técnica sólida para evoluir o simulador, alimentar imagens reais e gerar resultados para o relatório final.

## 9. Próximos passos recomendados

Os próximos passos são calibrar o pipeline com a base MVTec AD real, revisar os limiares do OpenCV, ampliar o conjunto de métricas, gerar gráficos, registrar imagens com anotações de decisão e, futuramente, comparar o pipeline baseado em regras com técnicas de detecção de anomalias por aprendizado de máquina.

## Atualização da interface e alimentação do dataset

Esta versão adiciona uma tela inicial para configuração de cenário antes da apresentação visual. Nela é possível ajustar dificuldade, competência humana, quantidade de peças e velocidade da animação. A interface foi redesenhada com visual mais próximo de terminal, fundo preto, menos caixas visuais e mais espaço útil para leitura. A esteira da máquina mostra a peça se deslocando pelas estações de entrada, massa, visão e decisão; cada operador humano também possui uma esteira própria, permitindo visualizar que humanos e máquina avaliam a mesma sequência de peças.

A CLI também recebeu comandos para preparação e aumento de dataset:

```bash
python main.py preparar-mvtec --origem caminho/para/mvtec_ad.zip --destino data/raw/mvtec --categoria metal_nut
python main.py aumentar-dataset --dataset data/raw/mvtec/metal_nut --variantes 2
```

O comando `preparar-mvtec` tenta localizar automaticamente a categoria `metal_nut` dentro de uma pasta extraída ou arquivo compactado. O comando `aumentar-dataset` cria pastas terminadas em `_aug`, com variações controladas das imagens originais. As variações incluem pequena rotação, translação, escala, redução de resolução, desfoque, ruído e ajuste de brilho/contraste. A intenção não é falsificar resultados, mas testar se o pipeline OpenCV continua estável quando a imagem se aproxima de condições menos ideais de câmera e iluminação.

Os comandos de simulação e interface agora aceitam parâmetros de cenário:

```bash
python main.py simular --dificuldade dificil --competencia alta --limite 80
python main.py game --dificuldade medio --competencia elite --limite 40
```

A dificuldade altera a severidade do cenário, afetando a margem de tolerância visual, a probabilidade de massa fora da faixa e a pressão sobre o modelo humano. A competência humana ajusta habilidade visual, habilidade metrológica, resistência ao cansaço e probabilidade de distração dos operadores modelados.

## Simulação pixel-art com OpenCV real e bancada humana configurável

A interface `game` foi redesenhada para seguir o modelo pixel-art simplificado usado no seminário. A tela mantém fundo preto, cores sólidas, esteiras em blocos, máquina à esquerda, bancada humana à direita, prévia da peça enviada e placares separados. A aba de log foi removida da tela de apresentação; os eventos permanecem úteis internamente para depuração, mas não poluem a visualização.

A tela inicial permite configurar a quantidade de peças, a quantidade de humanos de 1 a 9, a quantidade de esteiras da automação de 1 a 3, a dificuldade, a competência humana, o intervalo de envio, a taxa de defeito sintético e a geração automática de catálogo. A navegação pode ser feita por teclado ou mouse. No teclado, use setas/WASD para alterar opções e ENTER para iniciar. Com mouse, use os botões `+`, `-`, `INICIAR` e `SAIR`.

Na simulação, a máquina não usa uma resposta visual pré-programada. Quando a peça chega ao estágio FOTO/OpenCV, o pipeline executa a leitura real da imagem, a segmentação, a análise de contornos e a extração de atributos geométricos e de textura. A máquina mede área, largura, altura, diâmetro equivalente, proporção do bounding box, circularidade, solidez, extensão, deformação de contorno, densidade de bordas, contraste local, assimetria horizontal, furo central e score de textura.

O lado humano e o lado máquina ajustam a entrada de novas peças conforme disponibilidade. Se mais de 70% dos postos estiverem livres, o intervalo de envio é reduzido gradualmente. Se houver ocupação elevada, a cadência aumenta o intervalo e a linha desacelera ou pausa. A máquina pode ser executada com até 3 esteiras paralelas; a bancada humana pode ser executada com até 9 operadores.

Ao final da fila, a interface mostra uma tela de relatório final com total de peças, sucessos, aprovadas erroneamente, reprovadas erroneamente, peças por minuto, peças por hora e percentual de sucesso para automação e humanos. A partir da tela final é possível voltar ao início ou encerrar.

## Catálogo e imagens mais realistas

O comando `preparar-catalogo` cria uma fila com `manifest.csv`, imagens reais e variações controladas. As variações foram ajustadas para aplicar riscos, manchas e amassamentos preferencialmente sobre a região material da peça, evitando inserir defeitos no centro escuro do furo ou em áreas de fundo. O pipeline de aumento usa uma máscara de material para selecionar regiões válidas antes de desenhar defeitos sintéticos.

```bash
python main.py preparar-catalogo --dataset data/raw/mvtec/metal_nut --destino data/processed/catalogo_simulacao --total 120 --taxa-defeito 0.28
python main.py game --dataset data/processed/catalogo_simulacao --humanos 9 --maquinas 2 --limite 120
```

A base MVTec AD não é redistribuída pelo projeto. Use `python main.py fonte-real` para ver a sequência recomendada de obtenção e preparação da fonte real.

## Atualização visual arcade

A interface Pygame foi reorganizada para apresentação em seminário. O fluxo agora possui três estados: menu arcade, briefing visual e simulação. O menu centraliza os parâmetros principais, o briefing explica a leitura das cores e das esteiras, e a simulação reduz texto operacional para dar prioridade à animação das peças, aos placares e à comparação visual entre máquina e bancada humana.

A tela de simulação mantém o OpenCV real no estágio de câmera da esteira automatizada. A chamada ao pipeline ocorre durante o ciclo da peça, e não como valor previamente inventado. A revisão visual removeu o painel de log da apresentação; logs continuam podendo ser acompanhados pelo console/arquivos quando a execução por CLI for usada.

A paleta foi reduzida para cores sólidas de alto contraste: azul para automação, roxo para bancada humana, verde para sucesso/baixa fadiga, amarelo para atenção/fadiga intermediária e vermelho para erro ou fadiga alta. Essa decisão busca leitura rápida em projeção e evita sobreposição de informações.

## Atualização: fullscreen, repertório visual e realismo operacional

A interface agora desenha em uma superfície lógica fixa e escala manualmente para o tamanho real da janela ou do modo fullscreen. Isso corrige o problema de tela cheia que mantinha a composição com proporção aparente incorreta em monitores 16:9. O atalho `F11` alterna tela cheia e a renderização usa `smoothscale` para reduzir serrilhados visuais sem alterar a composição arcade.

O gerador de imagens sintéticas foi ajustado para aplicar defeitos apenas sobre a região material da peça. A máscara de material remove o fundo e também o furo central da porca, evitando riscos e manchas em áreas onde não há peça. Os riscos agora são gerados como sulcos escuros com borda clara discreta, as manchas usam alteração local de intensidade/ruído e as deformações usam sombras suaves e bordas leves. A proposta é aproximar o grayscale de um cenário industrial, em vez de desenhar linhas brancas artificiais.

O pipeline OpenCV passou a retirar o furo central da análise superficial, mede textura residual local, bordas dentro da peça, linearidade de riscos por linhas prováveis e razão entre contorno e casco convexo. Isso reforça a leitura de tamanho, forma, deformação e defeitos superficiais sem usar o gabarito da peça como resposta.

O modelo humano foi suavizado para evitar comportamento exagerado. A fadiga cresce de forma discreta conforme dificuldade e experiência, a recuperação ocorre em eventos a cada 0,5 s quando o operador fica ocioso, e dúvida/distração influenciam tempo e confiança sem tornar o operador artificialmente incapaz.

## Migração da interface para Qt/PySide6

A interface principal `python main.py game` foi migrada de Pygame para Qt/PySide6. A troca foi feita para resolver limitações de fullscreen, escala 16:9, nitidez de texto e necessidade de alternar entre visão física da célula e visão lógica Ladder/CLP. A camada antiga `game_pygame.py` permanece apenas como compatibilidade de importação; ela redireciona para a nova interface Qt.

A tela Qt trabalha em janela redimensionável e fullscreen nativo (`F11`). O ciclo temporal usa `QTimer`, e a pintura é feita com `QPainter`, o que melhora a renderização vetorial de textos, painéis, esteiras e diagrama Ladder. Durante a simulação, `L` alterna entre a visualização do processo físico e o diagrama Ladder virtual, onde contatos e bobinas ficam verdes conforme os sinais lógicos estão verdadeiros.

A simulação industrial usa cadência fixa e filas. A linha não acelera artificialmente para esconder gargalos; quando a máquina ou os humanos atrasam, as peças acumulam no alimentador. A máquina funciona em pipeline: quando uma peça já saiu da balança e avançou para foto/OpenCV, a mesma esteira pode receber outra peça na etapa de pesagem. Isso permite simular escala maior com até três esteiras automatizadas e até nove operadores humanos.

Para ensaios longos, use o fator de tempo:

```bash
python main.py game --dataset data/processed/catalogo_simulacao --limite 500 --tempo 2.0
```

Os valores aceitos são `1.0`, `2.0` e `4.0`. O fator acelera a simulação inteira, sem alterar a ordem lógica dos eventos.
