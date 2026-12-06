# Algoritmo Genético Tradicional × Adaptativo na função Jump

Trabalho final da disciplina **Otimização de Sistemas** (Ciência da Computação, PUC Minas), prof. Maury Gouvêa.

**Autores:** André Luiz Santos Moreira da Silva e Arthur Braga de Campos Tinoco.

## O que é

Implementação e comparação, em Python, de três variantes do **(μ+1) GA** de Dang et al. (2018, *IEEE Transactions on Evolutionary Computation*) na **função Jump**, um problema clássico para estudar a fuga de ótimos locais:

| Algoritmo | Controle da taxa de mutação `χ/n` |
|---|---|
| GA tradicional | `χ = 1` fixo (taxa padrão) |
| GA Dang, taxa alta | `χ = 2,6` fixo |
| **GA adaptativo (proposto)** | `χ` começa em 1 e é multiplicado por 1,2 a cada `2n` gerações sem melhora da melhor aptidão (limite `χ ≤ 2`); volta a 1 quando há melhora |

A comparação usa três medidas: melhor aptidão encontrada, número de gerações até o ótimo e quantidade de execuções que alcançam o ótimo global.

## Principais resultados

Na comparação principal (E1: `n` de 50 a 1000, `k` de 2 a 6, 100 execuções por configuração, 7.500 no total):

| Algoritmo | Execuções que acharam o ótimo (de 2.500) | Taxa |
|---|---|---|
| GA tradicional | 1.684 | 67,4% |
| GA Dang, taxa alta | 1.866 | 74,6% |
| **GA adaptativo** | **1.908** | **76,3%** |

O GA adaptativo nunca teve o pior tempo esperado (ERT) entre os três em nenhum dos 25 problemas. Os testes estatísticos (Mann-Whitney, Fisher, A12) e os demais experimentos estão em `Resultados/tabelas_relatorio.md`.

## Estrutura do repositório

```
Documentacao/    código-fonte em Python e documentação técnica (DOCUMENTACAO.md)
Resultados/      dados brutos, resumos, tabelas e gráficos gerados pelos scripts
Instrucoes/      enunciado do trabalho e proposta aprovada
```

Arquivos principais de `Documentacao/`:

| Arquivo | Função |
|---|---|
| `funcao_jump.py` | função Jump e aptidões do ótimo global e do platô |
| `algoritmo_genetico.py` | (μ+1) GA com taxa fixa ou adaptativa |
| `experimentos.py` | baterias de experimentos E1 a E5 |
| `estatisticas.py` | ERT, teste de Mann-Whitney, teste exato de Fisher |
| `analise.py` | resumos e tabelas a partir dos resultados brutos |
| `graficos.py` | gráficos dos experimentos |

## Como executar

Requisitos: **Python 3.12 ou superior**. O algoritmo e a análise usam apenas a biblioteca padrão; somente `graficos.py` precisa do **matplotlib** (`pip install matplotlib`).

```bash
cd Documentacao
python3 experimentos.py          # roda E1 a E5 (cerca de 17 min em 2 núcleos)
python3 analise.py               # gera Resultados/resumos/ e Resultados/tabelas_relatorio.md
python3 graficos.py              # gera Resultados/graficos/
```

Opções úteis:

```bash
python3 experimentos.py e1 e3            # roda só alguns experimentos
python3 experimentos.py --repeticoes 5   # teste rápido
```

Cada execução usa uma semente determinística, então os mesmos comandos reproduzem exatamente os mesmos números. Os resultados brutos já estão em `Resultados/brutos/`, e é possível rodar só `analise.py` e `graficos.py` sem refazer os experimentos.

## Experimentos

| Experimento | O que avalia | Execuções |
|---|---|---|
| E1 | comparação principal dos três algoritmos | 7.500 |
| E2 | dinâmica da população (aptidão, `χ` e diversidade) | 90 |
| E3 | varredura da taxa de mutação fixa (valida a implementação contra Dang et al.) | 2.160 |
| E4 | escolha dos parâmetros do GA adaptativo | 2.700 |
| E5 | papel do crossover (`p_c = 1` contra `p_c = 0`) | 720 |

## Referência principal

D.-C. Dang et al. *Escaping Local Optima Using Crossover With Emergent Diversity*. IEEE Transactions on Evolutionary Computation, v. 22, n. 3, 2018.
