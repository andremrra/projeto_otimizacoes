# Documentação do projeto — GA tradicional × GA adaptativo na função Jump_k

> **Trabalho Final — Otimização de Sistemas (PUC Minas, Prof. Maury Gouvêa)**
> Tema escolhido: opção **(e)** do enunciado, "Algoritmo para escapar de ótimos locais".
> Proposta: *Comparação entre Algoritmo Genético Tradicional e Algoritmo Genético Adaptativo
> para Escape de Ótimos Locais utilizando a Jump Test Function* (`Instrucoes/PROPOSTA.md`).

Este arquivo registra **tudo o que foi feito**: o problema, o modelo, as decisões de
implementação, os experimentos, os resultados obtidos e, **ao final**, a descrição de cada
arquivo de resultado gerado em `Resultados/`.

---

## 1. O que o enunciado e a proposta pedem

* **Enunciado (opção e):** Dang et al. (2018) propõem um GA que escapa de ótimos locais graças à
  diversidade que surge naturalmente quando crossover e mutação atuam juntos. O grupo deve
  implementar um algoritmo **adaptativo** (genético ou outro baseado em população) e
  **comparar** seu desempenho com o algoritmo de Dang et al. (2018) na **Jump test function**.
* **Proposta do grupo:** implementar em Python um GA tradicional e um GA adaptativo em que
  **a taxa de mutação aumenta quando o algoritmo passa algumas gerações sem melhoria**, e
  compará-los por três métricas:
  1. melhor valor de fitness encontrado;
  2. número de gerações necessárias;
  3. quantidade de execuções que alcançam o ótimo global.

## 2. Estrutura das pastas

```
Trabalho-Otimizacao/
├── Instrucoes/        enunciado, proposta e artigo de Dang et al. (2018)  [não alterado]
├── Documentacao/      código-fonte + esta documentação
│   ├── funcao_jump.py         função Jump_k
│   ├── algoritmo_genetico.py  (μ+1) GA com taxa de mutação fixa ou adaptativa
│   ├── estatisticas.py        resumo estatístico, ERT, Mann-Whitney, Fisher exato
│   ├── experimentos.py        define e executa as baterias e1…e5 → Resultados/brutos/
│   ├── analise.py             brutos → Resultados/resumos/ + Resultados/tabelas_relatorio.md
│   ├── graficos.py            resumos → Resultados/graficos/*.png
│   └── DOCUMENTACAO.md        este arquivo
└── Resultados/        tudo o que os scripts geram (descrito na última seção)
```

## 3. Como executar

Requisitos: **Python ≥ 3.12** (usa `random.binomialvariate`). O algoritmo e a análise usam
somente a biblioteca padrão; apenas `graficos.py` precisa do **matplotlib**
(no Debian: `apt-get install python3-matplotlib`).

```bash
cd Documentacao
python3 experimentos.py          # roda e1…e5 (≈ 17 min em 2 núcleos) → Resultados/brutos/
python3 analise.py               # → Resultados/resumos/ e Resultados/tabelas_relatorio.md
python3 graficos.py              # → Resultados/graficos/
```

Opções úteis: `python3 experimentos.py e1 e3` roda só alguns experimentos;
`--repeticoes 3` faz um teste rápido. Todas as execuções usam sementes determinísticas
(ver §5.4), então os mesmos comandos reproduzem exatamente os mesmos números.

---

## 4. Modelagem

### 4.1 Função Jump_k (`funcao_jump.py`)

Para um indivíduo x ∈ {0,1}ⁿ com |x| bits 1:

```
Jump_k(x) = k + |x|   se |x| = n  ou  |x| ≤ n − k
Jump_k(x) = n − |x|   caso contrário
```

* A aptidão cresce com o número de uns até o **platô de ótimos locais** (|x| = n − k, aptidão n).
* Entre o platô e o **ótimo global** 1ⁿ (aptidão n + k) existe um **vale** de largura k em que a
  aptidão é pior. Para escapar do platô, um algoritmo precisa "pular" k bits de uma vez —
  por mutação pura isso custa Θ(nᵏ) avaliações. É por isso que Jump_k é o problema-padrão
  para estudar escape de ótimos locais.
* É um problema de **maximização**; quanto maior k, mais difícil.

### 4.2 O (μ+1) GA de Dang et al. (2018) (`algoritmo_genetico.py`)

Implementado exatamente como o Algoritmo 1 do artigo:

```
P ← μ indivíduos aleatórios
enquanto 1ⁿ ∉ P  (e o orçamento não acabou):
    com probabilidade pc:  sorteia x, y ∈ P;  z ← mutação(crossover_uniforme(x, y))
    senão:                 sorteia x ∈ P;     z ← mutação(x)
    P ← P ∪ {z}
    remove de P um indivíduo de menor aptidão (empates sorteados)
```

| Componente | Escolha (igual ao artigo) |
|---|---|
| Representação | cadeia de n bits |
| Seleção dos pais | uniforme na população (com reposição) |
| Crossover | uniforme (cada bit vem de um dos pais com prob. 1/2), `pc = 1` |
| Mutação | padrão: cada bit inverte com prob. p_m = χ/n |
| Substituição | estado estacionário: entra o filho, sai um dos piores (empate sorteado) |
| Tamanho da população | μ = ⌈4e·ln n⌉ (43 para n=50 … 76 para n=1000) |

**Geração.** Como o GA é de estado estacionário, cada iteração do laço gera **um** filho e é
chamada aqui de *geração*. O número de avaliações da função é `μ + gerações` (ambos são salvos).

### 4.3 Os três algoritmos comparados

Os três são o mesmo (μ+1) GA; **muda apenas o controle de χ** (taxa p_m = χ/n):

| Nome nos arquivos | Descrição | Controle de χ |
|---|---|---|
| `tradicional` | GA de Dang et al. com a taxa padrão | χ = 1 fixo |
| `dang_taxa_alta` | GA de Dang et al. com a "taxa alta" do artigo (melhor χ para n=500, k=4 na Fig. 5 deles) | χ = 2,6 fixo |
| `adaptativo` | **proposta deste trabalho** | χ começa em 1; a cada `paciência` gerações sem melhoria do melhor indivíduo, χ ← min(χ·fator, χ_max); se o melhor melhora, χ volta a 1 |

Parâmetros do adaptativo (escolhidos pelo experimento E4, §6): **fator = 1,2**,
**χ_max = 2,0**, **paciência = 2·n gerações**.

Ideia do adaptativo: enquanto o GA está subindo a encosta, a taxa padrão 1/n é suficiente;
quando ele empaca no platô (o melhor indivíduo não melhora mais), aumentar a mutação gera
mais genótipos diferentes — e é essa **diversidade** que o crossover usa para montar o
ótimo global (o mecanismo descrito por Dang et al.).

### 4.4 Métricas

| Métrica | Como é calculada |
|---|---|
| Sucesso | a execução achou 1ⁿ dentro do orçamento de gerações |
| Taxa de sucesso | sucessos / execuções |
| Melhor aptidão | maior Jump_k encontrada na execução (n+k = ótimo; n = preso no platô) |
| Gerações até o ótimo | gerações das execuções com sucesso (média, desvio, mediana, quartis) |
| ERT | *Expected Running Time*: gerações somadas de todas as execuções (inclusive as que falharam) ÷ número de sucessos. Penaliza falhas sem descartá-las |
| Chegada ao platô | 1ª geração em que algum indivíduo atinge aptidão ≥ n |
| Mann-Whitney U | compara as gerações de dois algoritmos (bilateral, α = 0,05); execuções que falharam entram com o orçamento esgotado (pior que qualquer sucesso). Também se reporta o A12 de Vargha-Delaney (< 0,5 ⇒ o 1º algoritmo tende a usar menos gerações) |
| Fisher exato | compara o número de sucessos de dois algoritmos (bilateral) |

---

## 5. Decisões de implementação

1. **Indivíduo = inteiro do Python.** O bit i do inteiro é o gene i. Contar uns é
   `int.bit_count()`, o crossover uniforme é `(x & m) | (y & ~m)` com uma máscara aleatória `m`.
   É simples de ler e ~250 mil gerações/s por núcleo, sem NumPy.
2. **Mutação por contagem binomial.** Inverter cada bit com prob. p_m é estatisticamente
   idêntico a sortear K ~ Binomial(n, p_m) e inverter K posições distintas sorteadas; a 2ª
   forma é muito mais rápida.
3. **Orçamento (`max_geracoes`).** Sem ele, execuções ruins poderiam durar indefinidamente, e as
   métricas "melhor aptidão" e "quantidade de sucessos" da proposta só fazem sentido com um
   limite. Em E1 o limite é **100·n gerações**; em E2–E4 é 10⁶ (na prática ilimitado) para
   medir o tempo real até o ótimo; em E5 é 10⁷.
4. **Sementes reprodutíveis.** Cada execução usa `random.Random(semente)` com a semente em texto
   `"experimento|algoritmo|n=..|k=..|pc=..|repetição"`, salva junto com o resultado.
5. **Paralelismo.** As execuções são independentes e distribuídas com `multiprocessing.Pool`.
6. **Estatística sem dependências.** Mann-Whitney (aproximação normal com correção de empates)
   e Fisher exato foram implementados em `estatisticas.py` (validados contra valores
   conhecidos: amostras [1..5] × [6..10] dão p ≈ 0,009, como na tabela exata, p = 0,008).

---

## 6. Experimentos

| Código | Objetivo | Configuração | Execuções |
|---|---|---|---|
| **E1** comparação principal | responder às 3 perguntas da proposta | n ∈ {50, 100, 200, 500, 1000}, k ∈ {2,…,6}, 3 algoritmos, **100 repetições**, orçamento 100·n | 7 500 |
| **E2** dinâmica | ver *como* cada algoritmo escapa do platô | n = 200, k = 4, 3 algoritmos, 30 repetições, estado da população a cada 20 gerações | 90 |
| **E3** varredura de χ fixo | reproduzir a Fig. 5 de Dang et al. e localizar a melhor taxa fixa | n ∈ {100, 500}, k ∈ {3, 4}, χ ∈ {0,6; 0,8; …; 4,0}, 30 repetições | 2 160 |
| **E4** sensibilidade do adaptativo | escolher os parâmetros do adaptativo | n ∈ {100, 500}, k = 4, fator ∈ {1,2; 1,5; 2}, χ_max ∈ {1,5; 2; 2,5; 3; 4}, paciência ∈ {0,5n; n; 2n}, 30 repetições | 2 700 |
| **E5** papel do crossover | mostrar que o escape vem de crossover + diversidade | n ∈ {50, 75, 100}, k ∈ {2, 3}, tradicional e adaptativo, pc ∈ {1, 0}, 30 repetições | 720 |

---

## 7. Registro do que foi feito (diário de desenvolvimento)

1. **Leitura do material.** Lidos `Instrucoes/PROPOSTA.md`, o enunciado `OS_Trab-Final.pdf`
   (opção e) e o artigo de Dang et al. (2018). Do artigo foram extraídos: o Algoritmo 1, a
   definição de Jump_k, μ = 4e·ln n, pc = 1, crossover uniforme, mutação padrão, 100
   repetições por configuração, a varredura de χ (Fig. 5) e a "taxa alta" χ = 2,6 (Fig. 6).
2. **Ambiente.** Python 3.13 sem NumPy/SciPy na máquina (2 núcleos, 1 GB de RAM). Optou-se por
   código só com a biblioteca padrão; o matplotlib foi instalado via `apt` apenas para as figuras.
3. **Implementação** de `funcao_jump.py` e `algoritmo_genetico.py` (§4–5).
4. **Validação contra o artigo.** Antes de qualquer comparação, uma varredura preliminar de χ
   para n = 500 reproduziu a tendência da Fig. 5 de Dang et al.: χ < 1 piora muito, χ entre 2 e
   2,6 é o melhor, χ alto demais volta a piorar. A versão completa disso é o E3 — e ele achou
   **exatamente χ = 2,6 como melhor taxa para n = 500, k = 4**, o mesmo valor do artigo.
5. **Estatística** (`estatisticas.py`): resumo, ERT, Mann-Whitney e Fisher exato, conferidos com
   exemplos de valor conhecido.
6. **Calibração do adaptativo (E4)** — feita **antes** da comparação principal, só com k = 4 e
   n ∈ {100, 500}:
   * 1ª rodada com χ_max ∈ {2, 3, 4}: χ_max = 2 foi o melhor, mas estava na borda da grade.
   * 2ª rodada (a que está salva) com χ_max ∈ {1,5; 2; 2,5; 3; 4}: χ_max = 2 continuou sendo o
     melhor no conjunto dos dois n. O fator e a paciência mudam pouco o resultado (diferenças
     comparáveis ao ruído de 30 repetições); χ_max é o parâmetro que importa.
   * Escolhida a configuração 1ª colocada: **fator 1,2; χ_max 2,0; paciência 2·n**.
7. **Execução das baterias** E1, E2, E3 e E5 com os parâmetros fixados (≈ 15 min no total).
8. **Análise** (`analise.py`) e **figuras** (`graficos.py`). Ajuste feito durante a análise:
   nas curvas do E2, χ e diversidade passaram a ser médias **só das execuções ainda em
   andamento** (antes, execuções já encerradas puxavam a média do χ do adaptativo para 1,
   porque χ volta a 1 quando o ótimo é encontrado).

---

## 8. Resultados obtidos

Tabelas completas: `Resultados/tabelas_relatorio.md`. Figuras: `Resultados/graficos/`.

### 8.1 Resposta às três perguntas da proposta (E1: 25 problemas × 100 execuções)

| Algoritmo | Execuções que acharam o ótimo (orçamento 100·n) |
|---|---|
| GA tradicional (χ = 1) | 1 684 / 2 500 (**67,4 %**) |
| GA Dang taxa alta (χ = 2,6) | 1 866 / 2 500 (74,6 %) |
| **GA adaptativo** | **1 908 / 2 500 (76,3 %)** — maior total |

Placar do teste de Mann-Whitney sobre as gerações (α = 0,05) nos 25 pares (n, k):

| Comparação | Melhor | Empate | Pior |
|---|---|---|---|
| Adaptativo × tradicional | **12** | 9 | 4 |
| Adaptativo × Dang taxa alta | 5 | 10 | 10 |
| Dang taxa alta × tradicional | 14 | 2 | 9 |

* **Quantidade de execuções que alcançam o ótimo.** O adaptativo teve o maior total. Contra o
  tradicional, ele acha o ótimo significativamente mais vezes (Fisher, p < 0,05) em todos os
  problemas com n ≥ 500 e k ≥ 4, em n = 1000 com k = 3 e em n = 200 com k ∈ {4, 5} (ex.: n = 1000, k = 6: 66 contra 20
  sucessos; n = 1000, k = 4: 100 contra 69). Perde só em n = 50, k = 4 (73 contra 87).
* **Número de gerações.** Com n ≥ 500 o adaptativo usa significativamente menos gerações que o
  tradicional nos 10 problemas (ex.: n = 1000, k = 4: ERT 39 685 contra 106 772); em n = 200
  ganha em k ∈ {4, 5} e empata nos demais. As 4 derrotas são em n ∈ {50, 100} com k ∈ {3, 4}:
  o problema é tão curto que a taxa padrão já basta e o aumento de χ atrapalha.
* **Melhor fitness.** Como Jump_k só tem dois patamares relevantes (platô = n, ótimo = n + k),
  a melhor aptidão média segue a taxa de sucesso: quem não acha o ótimo fica preso no platô
  (figura `e1_melhor_aptidao.png`).
* **Contra o GA de Dang com taxa alta fixa (χ = 2,6):** a taxa alta é ligeiramente melhor em
  n grande (ela é a taxa ótima para n = 500), mas **muito pior em n pequeno** (ex.: n = 50,
  k = 2: 1 342 gerações contra 754). Em **nenhum** dos 25 problemas o adaptativo tem o pior ERT
  dos três:
  ele fica próximo do melhor algoritmo em cada regime **sem precisar conhecer de antemão o
  melhor χ** — essa robustez é o principal argumento a favor da proposta. A taxa fixa de 2,6
  depende de uma sintonia que o próprio artigo fez para n = 500, k = 4.

### 8.2 Como o escape acontece (E2, n = 200, k = 4)

* Todos chegam ao platô em ≈ 2 000 gerações (taxa alta: ≈ 2 700, pois muta demais na subida).
* Ao chegar ao platô, a **diversidade despenca** (de 58 para ≈ 40 genótipos distintos no
  tradicional): a população converge para poucos ótimos locais.
* O adaptativo detecta a estagnação, sobe χ até 2 e **recupera a diversidade bem mais rápido**
  (≈ 55 genótipos em ~6 000 gerações, contra ~50 no tradicional) — é a diversidade que o
  crossover usa para montar 1ⁿ, exatamente o mecanismo descrito por Dang et al.
* Mediana até o ótimo: tradicional 10 632, adaptativo 8 990, taxa alta 7 043 gerações.

### 8.3 Taxa fixa (E3) e sensibilidade do adaptativo (E4)

* E3: melhor χ fixo = 1,4 (n = 100, k = 3); 1,8 (n = 100, k = 4); 2,2 (n = 500, k = 3);
  2,6 (n = 500, k = 4). **O melhor χ cresce com n e k** — logo, uma taxa fixa precisa ser
  sintonizada para cada problema, o que motiva a taxa adaptativa.
* E4: χ_max é o parâmetro dominante (χ_max = 4 deixa o adaptativo 2,5–3,7× mais lento);
  fator e paciência têm efeito pequeno.

### 8.4 Papel do crossover (E5)

* Sem crossover (pc = 0) o GA vira um (μ+1) EA e precisa de Θ(nᵏ) gerações: para n = 100,
  k = 3, o tradicional gasta em média **2,75 milhões** de gerações sem crossover contra
  **2 213** com crossover (≈ 1 200× mais rápido). Crossover é melhor em todos os 12 casos
  (p < 10⁻¹⁰).
* Sem crossover, aumentar a mutação ajuda muito mais: o adaptativo é 3,1–4,6× mais rápido que o
  tradicional em k = 3 (p < 0,002), pois pular k bits fica mais provável com χ maior.

## 9. Limitações e observações para o relatório

* Os parâmetros do adaptativo foram calibrados em k = 4, n ∈ {100, 500}, que também fazem parte
  do E1. Os demais 23 problemas do E1 não participaram da calibração.
* O orçamento de 100·n gerações do E1 é uma escolha do trabalho (o artigo não usa limite);
  ele torna mensuráveis a "melhor aptidão" e o "número de sucessos" pedidos na proposta. O
  tempo sem limite aparece em E2–E4.
* A "taxa alta" χ = 2,6 foi tirada do artigo (melhor valor para n = 500, k = 4); não foi
  re-sintonizada para cada problema.
* O artigo de Dang et al. é de 2018; o enunciado também exige ao menos dois trabalhos
  relacionados de journal a partir de 2023 na revisão de literatura — isso é tarefa do texto do
  artigo, não do código.

## 10. Referências

* DANG, D.-C. et al. Escaping Local Optima Using Crossover With Emergent Diversity. *IEEE
  Transactions on Evolutionary Computation*, v. 22, n. 3, p. 484–497, 2018.
* JANSEN, T.; WEGENER, I. The analysis of evolutionary algorithms — a proof that crossover
  really can help. *Algorithmica*, v. 34, n. 1, p. 47–66, 2002. (origem da função Jump_k)
* HANSEN, N. et al. COCO: a platform for comparing continuous optimizers in a black-box
  setting. *Optimization Methods and Software*, v. 36, n. 1, 2021. (definição do ERT)
* VARGHA, A.; DELANEY, H. D. A critique and improvement of the CL common language effect size
  statistics of McGraw and Wong. *J. Educational and Behavioral Statistics*, v. 25, n. 2, 2000.

---

## 11. Arquivos de resultado (`Resultados/`) — o que cada um significa

Todos são gerados pelos scripts; nada foi editado à mão. Ordem: `experimentos.py` → `brutos/`,
`analise.py` → `resumos/` + `tabelas_relatorio.md`, `graficos.py` → `graficos/`.

### 11.1 `brutos/` — resultados brutos (uma entrada por execução do GA)

Todos os arquivos brutos têm a mesma estrutura:

```json
{
  "experimento": "e1_comparacao_principal",
  "descricao":   "texto explicando o experimento",
  "parametros":  { ... grade usada: n, k, algoritmos/taxas, orçamento, repetições ... },
  "ambiente":    { "data", "python", "plataforma", "processos", "duracao_segundos" },
  "execucoes":   [ { ...uma execução... }, ... ]
}
```

Campos de cada item de `execucoes`:

| Campo | Significado |
|---|---|
| `experimento` | código do experimento (`e1` … `e5`) |
| `algoritmo` | `tradicional`, `dang_taxa_alta`, `adaptativo` (E1, E2, E5); `fixa_chi_<χ>` (E3); `adaptativo_f<fator>_max<χ_max>_p<paciência>` (E4) |
| `n`, `k` | tamanho da cadeia e largura do vale da Jump_k |
| `mu` | tamanho da população (⌈4e·ln n⌉) |
| `pc` | probabilidade de crossover (1 = sempre; 0 = só mutação) |
| `max_geracoes` | orçamento da execução |
| `repeticao` | índice da repetição (0, 1, …) |
| `semente` | semente usada no gerador aleatório (reproduz a execução exatamente) |
| `sucesso` | `true` se achou o ótimo global 1ⁿ dentro do orçamento |
| `melhor_aptidao` | melhor Jump_k obtida (n + k = ótimo global; n = platô de ótimos locais) |
| `geracoes` | gerações executadas (até o ótimo; ou = `max_geracoes` se falhou) |
| `avaliacoes` | avaliações da função = `mu` + `geracoes` |
| `geracao_chegada_plato` | 1ª geração com aptidão ≥ n (0 = já na população inicial; −1 = nunca) |
| `chi_final` | χ no fim (a taxa final é χ/n; no adaptativo volta a 1 quando acha o ótimo) |
| `historico` | **só no E2**: lista de `[geração, melhor aptidão, aptidão média da população, χ, nº de genótipos distintos]`, registrada a cada 20 gerações e no fim |

| Arquivo | Conteúdo |
|---|---|
| `brutos/e1_comparacao_principal.json` | **E1** — 7 500 execuções: 3 algoritmos × n ∈ {50, 100, 200, 500, 1000} × k ∈ {2,…,6} × 100 repetições, orçamento 100·n. Base das três métricas da proposta |
| `brutos/e2_dinamica.json` | **E2** — 90 execuções (3 algoritmos × 30) em n = 200, k = 4, com `historico` da população |
| `brutos/e3_varredura_taxa_fixa.json` | **E3** — 2 160 execuções do GA com χ fixo de 0,6 a 4,0 (passo 0,2), n ∈ {100, 500}, k ∈ {3, 4}, 30 repetições |
| `brutos/e4_sensibilidade_adaptativo.json` | **E4** — 2 700 execuções do adaptativo em 45 combinações de (fator, χ_max, paciência), n ∈ {100, 500}, k = 4, 30 repetições |
| `brutos/e5_papel_crossover.json` | **E5** — 720 execuções: tradicional e adaptativo, com (pc = 1) e sem (pc = 0) crossover, n ∈ {50, 75, 100}, k ∈ {2, 3}, 30 repetições, orçamento 10⁷ |

### 11.2 `resumos/` — estatísticas agregadas (geradas a partir dos brutos)

Em todos, cada item de `configuracoes` traz as métricas de um grupo de execuções iguais:
`execucoes`, `sucessos`, `taxa_sucesso`, `melhor_aptidao`, `geracoes_ate_otimo` (só execuções
com sucesso), `avaliacoes_ate_otimo`, `ert_geracoes` e `geracao_chegada_plato`. Os campos que
são distribuições trazem `n` (tamanho da amostra), `media`, `desvio_padrao`, `mediana`, `q1`,
`q3`, `minimo`, `maximo`. As comparações trazem `geracoes_mann_whitney` (`U`, `z`, `p_valor`,
`A12`), `sucessos_fisher_p_valor` e `veredito_para_a` (`melhor`/`empate`/`pior` para o
algoritmo `a` em relação ao `b`, com α = 0,05).

| Arquivo | Conteúdo |
|---|---|
| `resumos/e1_comparacao_principal.json` | métricas por (n, k, algoritmo); `comparacoes` adaptativo×tradicional, adaptativo×taxa alta e taxa alta×tradicional em cada (n, k); `placar_mann_whitney` (quantos problemas cada um ganhou/empatou/perdeu); `totais_por_algoritmo` (todas as 2 500 execuções de cada algoritmo) |
| `resumos/e2_dinamica.json` | métricas por algoritmo e `curvas_medias`: para cada geração (passo 20) a mediana da melhor aptidão, a média de aptidão da população, χ médio e nº médio de genótipos distintos (estes três só das execuções em andamento, com sua contagem em `execucoes_em_andamento`) e a fração de execuções que já acharam o ótimo |
| `resumos/e3_varredura_taxa_fixa.json` | métricas por (n, k, χ) e `melhor_chi_por_problema` (o χ de menor média de gerações em cada (n, k), comparado com χ = 1) |
| `resumos/e4_sensibilidade_adaptativo.json` | métricas por (n, fator, χ_max, paciência), cada uma com `desempenho_relativo` (média de gerações ÷ melhor média do mesmo n; 1,0 = melhor); `ranking_parametros` ordena as 45 combinações pela média desse desempenho relativo nos dois n (a 1ª colocada é a usada no GA adaptativo) |
| `resumos/e5_papel_crossover.json` | métricas por (n, k, pc, algoritmo) e `comparacoes` com crossover × sem crossover (para cada algoritmo) e adaptativo × tradicional (para cada pc) |

### 11.3 `tabelas_relatorio.md`

Tabelas em Markdown, prontas para copiar para o artigo, com os números principais de cada
experimento (E1 completo com testes, totais e placar; E2; melhor χ do E3; ranking do E4; E5).

### 11.4 `graficos/` — figuras para o artigo (PNG, 150 dpi)

| Arquivo | O que mostra |
|---|---|
| `graficos/e1_taxa_sucesso.png` | % de execuções que acharam o ótimo × n, um painel por k, uma linha por algoritmo (E1) |
| `graficos/e1_ert.png` | ERT (gerações esperadas até o ótimo, escala log) × n, um painel por k (E1) |
| `graficos/e1_melhor_aptidao.png` | melhor aptidão média normalizada, (aptidão − n)/k: 0 = preso no platô, 1 = ótimo global (E1) |
| `graficos/e2_dinamica.png` | ao longo das gerações (n = 200, k = 4): melhor aptidão, χ, diversidade (genótipos distintos) e fração de execuções que já acharam o ótimo (E2) |
| `graficos/e3_varredura_taxa.png` | média de gerações até o ótimo × χ fixo, para n = 100 e n = 500 (equivalente à Fig. 5 de Dang et al.) (E3) |
| `graficos/e4_sensibilidade.png` | média de gerações do adaptativo × χ_max; a faixa mostra a variação entre as 9 combinações de fator e paciência (E4) |
| `graficos/e5_crossover.png` | gerações até o ótimo (log) com e sem crossover, para tradicional e adaptativo (E5) |
