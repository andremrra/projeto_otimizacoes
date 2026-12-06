"""Executa as baterias de experimentos e salva os resultados brutos em JSON.

Uso:
    python3 experimentos.py                 # roda todos os experimentos
    python3 experimentos.py e1 e3           # roda só os experimentos indicados
    python3 experimentos.py --repeticoes 5  # teste rápido (5 repetições por configuração)

Cada execução do GA recebe uma semente própria, derivada do nome do experimento,
da configuração e do número da repetição; por isso os resultados são reprodutíveis.
"""

import argparse
import json
import os
import platform
import sys
import time
from dataclasses import asdict
from datetime import datetime
from multiprocessing import Pool
from pathlib import Path

from algoritmo_genetico import TaxaAdaptativa, TaxaFixa, executar_ga, tamanho_populacao_padrao

PASTA_BRUTOS = Path(__file__).resolve().parent.parent / "Resultados" / "brutos"

# --------------------------------------------------------------------------
# Algoritmos comparados (diferem apenas no controle da taxa de mutação χ/n)
# --------------------------------------------------------------------------

TAXA_TRADICIONAL = {"tipo": "fixa", "chi": 1.0}       # Dang et al., taxa padrão 1/n
TAXA_DANG_ALTA = {"tipo": "fixa", "chi": 2.6}         # Dang et al., "taxa alta" 2,6/n
TAXA_ADAPTATIVA = {                                   # proposta deste trabalho
    "tipo": "adaptativa",
    "chi_inicial": 1.0,
    "fator": 1.2,
    "chi_max": 2.0,
    "paciencia_relativa": 2.0,   # paciência = paciencia_relativa · n gerações
}                                # (valores escolhidos pelo experimento e4)

ALGORITMOS = {
    "tradicional": TAXA_TRADICIONAL,
    "dang_taxa_alta": TAXA_DANG_ALTA,
    "adaptativo": TAXA_ADAPTATIVA,
}


def criar_taxa(especificacao: dict, n: int):
    if especificacao["tipo"] == "fixa":
        return TaxaFixa(especificacao["chi"])
    return TaxaAdaptativa(
        chi_inicial=especificacao["chi_inicial"],
        fator=especificacao["fator"],
        chi_max=especificacao["chi_max"],
        paciencia=max(1, round(especificacao["paciencia_relativa"] * n)),
    )


# --------------------------------------------------------------------------
# Definição das baterias de experimentos
# --------------------------------------------------------------------------

def tarefa(experimento, algoritmo, taxa, n, k, repeticao, max_geracoes,
           pc=1.0, intervalo_historico=0):
    """Descreve uma execução do GA (um dicionário simples, fácil de salvar)."""
    return {
        "experimento": experimento,
        "algoritmo": algoritmo,
        "taxa": taxa,
        "n": n,
        "k": k,
        "mu": tamanho_populacao_padrao(n),
        "pc": pc,
        "max_geracoes": max_geracoes,
        "repeticao": repeticao,
        "intervalo_historico": intervalo_historico,
    }


def e1_comparacao_principal(repeticoes=100):
    """Os três algoritmos em vários n e k, com orçamento limitado de 100·n gerações."""
    parametros = {"n": [50, 100, 200, 500, 1000], "k": [2, 3, 4, 5, 6],
                  "algoritmos": ALGORITMOS, "max_geracoes": "100*n", "repeticoes": repeticoes}
    tarefas = [tarefa("e1", nome, taxa, n, k, r, max_geracoes=100 * n)
               for n in parametros["n"] for k in parametros["k"]
               for nome, taxa in ALGORITMOS.items() for r in range(repeticoes)]
    return parametros, tarefas


def e2_dinamica(repeticoes=30):
    """Evolução da população ao longo das gerações (aptidão, χ e diversidade)."""
    n, k, intervalo = 200, 4, 20
    parametros = {"n": n, "k": k, "algoritmos": ALGORITMOS, "max_geracoes": 10**6,
                  "intervalo_historico": intervalo, "repeticoes": repeticoes}
    tarefas = [tarefa("e2", nome, taxa, n, k, r, max_geracoes=10**6, intervalo_historico=intervalo)
               for nome, taxa in ALGORITMOS.items() for r in range(repeticoes)]
    return parametros, tarefas


def e3_varredura_taxa_fixa(repeticoes=30):
    """GA com χ fixo variando de 0,6 a 4,0 (reproduz a Fig. 5 de Dang et al.)."""
    chis = [round(0.6 + 0.2 * i, 1) for i in range(18)]
    parametros = {"n": [100, 500], "k": [3, 4], "chi": chis, "max_geracoes": 10**6,
                  "repeticoes": repeticoes}
    tarefas = [tarefa("e3", f"fixa_chi_{chi}", {"tipo": "fixa", "chi": chi}, n, k, r, 10**6)
               for n in parametros["n"] for k in parametros["k"]
               for chi in chis for r in range(repeticoes)]
    return parametros, tarefas


def e4_sensibilidade_adaptativo(repeticoes=30):
    """Grade de parâmetros do GA adaptativo (fator, χ máximo e paciência)."""
    parametros = {"n": [100, 500], "k": [4], "fator": [1.2, 1.5, 2.0], "chi_max": [1.5, 2.0, 2.5, 3.0, 4.0],
                  "paciencia_relativa": [0.5, 1.0, 2.0], "max_geracoes": 10**6,
                  "repeticoes": repeticoes}
    tarefas = []
    for n in parametros["n"]:
        for fator in parametros["fator"]:
            for chi_max in parametros["chi_max"]:
                for paciencia in parametros["paciencia_relativa"]:
                    taxa = {"tipo": "adaptativa", "chi_inicial": 1.0, "fator": fator,
                            "chi_max": chi_max, "paciencia_relativa": paciencia}
                    nome = f"adaptativo_f{fator}_max{chi_max}_p{paciencia}"
                    tarefas += [tarefa("e4", nome, taxa, n, 4, r, 10**6) for r in range(repeticoes)]
    return parametros, tarefas


def e5_papel_crossover(repeticoes=30):
    """Tradicional e adaptativo com crossover (pc = 1) e sem crossover (pc = 0)."""
    parametros = {"n": [50, 75, 100], "k": [2, 3], "pc": [1.0, 0.0],
                  "algoritmos": {"tradicional": TAXA_TRADICIONAL, "adaptativo": TAXA_ADAPTATIVA},
                  "max_geracoes": 10**7, "repeticoes": repeticoes}
    tarefas = [tarefa("e5", nome, taxa, n, k, r, 10**7, pc=pc)
               for n in parametros["n"] for k in parametros["k"] for pc in parametros["pc"]
               for nome, taxa in parametros["algoritmos"].items() for r in range(repeticoes)]
    return parametros, tarefas


EXPERIMENTOS = {
    "e1": ("e1_comparacao_principal", e1_comparacao_principal),
    "e2": ("e2_dinamica", e2_dinamica),
    "e3": ("e3_varredura_taxa_fixa", e3_varredura_taxa_fixa),
    "e4": ("e4_sensibilidade_adaptativo", e4_sensibilidade_adaptativo),
    "e5": ("e5_papel_crossover", e5_papel_crossover),
}


# --------------------------------------------------------------------------
# Execução
# --------------------------------------------------------------------------

def executar_tarefa(t: dict) -> dict:
    semente = f"{t['experimento']}|{t['algoritmo']}|n={t['n']}|k={t['k']}|pc={t['pc']}|{t['repeticao']}"
    resultado = executar_ga(
        n=t["n"], k=t["k"], mu=t["mu"], taxa=criar_taxa(t["taxa"], t["n"]),
        max_geracoes=t["max_geracoes"], seed=semente, pc=t["pc"],
        intervalo_historico=t["intervalo_historico"],
    )
    dados = asdict(resultado)
    if not t["intervalo_historico"]:
        del dados["historico"]
    saida = {chave: valor for chave, valor in t.items() if chave not in ("taxa", "intervalo_historico")}
    return {**saida, "semente": semente, **dados}


def rodar_experimento(codigo: str, repeticoes: int | None) -> Path:
    nome, definir = EXPERIMENTOS[codigo]
    parametros, tarefas = definir(repeticoes) if repeticoes else definir()
    print(f"[{nome}] {len(tarefas)} execuções...", flush=True)

    inicio = time.time()
    execucoes = []
    with Pool(os.cpu_count()) as pool:
        for i, resultado in enumerate(pool.imap(executar_tarefa, tarefas, chunksize=4), 1):
            execucoes.append(resultado)
            if i % max(1, len(tarefas) // 10) == 0:
                print(f"  {i}/{len(tarefas)} ({time.time() - inicio:.0f}s)", flush=True)

    conteudo = {
        "experimento": nome,
        "descricao": definir.__doc__,
        "parametros": parametros,
        "ambiente": {
            "data": datetime.now().isoformat(timespec="seconds"),
            "python": sys.version.split()[0],
            "plataforma": platform.platform(),
            "processos": os.cpu_count(),
            "duracao_segundos": round(time.time() - inicio, 1),
        },
        "execucoes": execucoes,
    }
    PASTA_BRUTOS.mkdir(parents=True, exist_ok=True)
    caminho = PASTA_BRUTOS / f"{nome}.json"
    caminho.write_text(json.dumps(conteudo, ensure_ascii=False, separators=(",", ":")))
    print(f"[{nome}] salvo em {caminho} ({conteudo['ambiente']['duracao_segundos']}s)", flush=True)
    return caminho


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("experimentos", nargs="*", help=f"entre {list(EXPERIMENTOS)} (padrão: todos)")
    parser.add_argument("--repeticoes", type=int, help="sobrescreve o número de repetições")
    args = parser.parse_args()
    desconhecidos = set(args.experimentos) - set(EXPERIMENTOS)
    if desconhecidos:
        parser.error(f"experimentos desconhecidos: {sorted(desconhecidos)}")
    for codigo in args.experimentos or EXPERIMENTOS:
        rodar_experimento(codigo, args.repeticoes)


if __name__ == "__main__":
    main()
