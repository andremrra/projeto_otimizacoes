"""Gera as figuras do relatório a partir dos resumos (Resultados/resumos/*.json).

Uso:
    python3 graficos.py        (rode antes o analise.py)

Saída: Resultados/graficos/*.png
"""

import json
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RESULTADOS = Path(__file__).resolve().parent.parent / "Resultados"
RESUMOS = RESULTADOS / "resumos"
GRAFICOS = RESULTADOS / "graficos"

# Uma cor fixa por algoritmo (paleta categórica validada para daltonismo).
CORES = {"tradicional": "#257de0", "dang_taxa_alta": "#f47230", "adaptativo": "#00b894"}
NOMES = {"tradicional": "GA tradicional (χ=1)", "dang_taxa_alta": "GA Dang taxa alta (χ=2,6)",
         "adaptativo": "GA adaptativo"}
CORES_SERIES = ["#257de0", "#f47230", "#00b894"]  # para séries que não são algoritmos

plt.rcParams.update({
    "figure.dpi": 150, "savefig.bbox": "tight", "font.size": 9,
    "axes.edgecolor": "#999999", "axes.labelcolor": "#191919", "axes.titlesize": 10,
    "xtick.color": "#666666", "ytick.color": "#666666", "text.color": "#191919",
    "axes.grid": True, "grid.color": "#e5e5e5", "grid.linewidth": 0.6,
    "axes.spines.top": False, "axes.spines.right": False,
    "lines.linewidth": 1.5, "lines.markersize": 5, "legend.frameon": False,
})


def carregar(nome: str):
    caminho = RESUMOS / f"{nome}.json"
    return json.loads(caminho.read_text()) if caminho.exists() else None


def salvar(figura, nome: str) -> None:
    GRAFICOS.mkdir(parents=True, exist_ok=True)
    figura.savefig(GRAFICOS / f"{nome}.png")
    plt.close(figura)
    print(f"gráfico salvo: graficos/{nome}.png")


def legenda_abaixo(figura, eixo, colunas=3):
    handles, rotulos = eixo.get_legend_handles_labels()
    linhas = -(-len(rotulos) // colunas)
    figura.legend(handles, rotulos, loc="lower center", ncol=colunas,
                  bbox_to_anchor=(0.5, -0.1 - 0.07 * linhas))


# --------------------------------------------------------------------------
# E1 — comparação principal
# --------------------------------------------------------------------------

def graficos_e1(r: dict) -> None:
    por_k = defaultdict(lambda: defaultdict(list))
    for c in r["configuracoes"]:
        por_k[c["k"]][c["algoritmo"]].append(c)
    ks = sorted(por_k)

    # taxa de sucesso dentro do orçamento
    figura, eixos = plt.subplots(1, len(ks), figsize=(2.3 * len(ks), 2.6), sharey=True)
    for eixo, k in zip(eixos, ks):
        for alg, confs in por_k[k].items():
            confs.sort(key=lambda c: c["n"])
            eixo.plot([c["n"] for c in confs], [100 * c["taxa_sucesso"] for c in confs],
                      marker="o", color=CORES[alg], label=NOMES[alg])
        eixo.set_title(f"k = {k}")
        eixo.set_xscale("log")
        eixo.set_xlabel("n")
    eixos[0].set_ylabel("Execuções que acharam o ótimo (%)")
    eixos[0].set_ylim(-3, 103)
    legenda_abaixo(figura, eixos[0])
    figura.suptitle("E1 — Taxa de sucesso com orçamento de 100·n gerações", y=1.06)
    salvar(figura, "e1_taxa_sucesso")

    # ERT (tempo esperado até o sucesso)
    figura, eixos = plt.subplots(1, len(ks), figsize=(2.3 * len(ks), 2.6), sharey=True)
    for eixo, k in zip(eixos, ks):
        for alg, confs in por_k[k].items():
            pontos = [(c["n"], c["ert_geracoes"]) for c in confs if c["ert_geracoes"] is not None]
            eixo.plot(*zip(*pontos), marker="o", color=CORES[alg], label=NOMES[alg])
        eixo.set_title(f"k = {k}")
        eixo.set_xscale("log")
        eixo.set_yscale("log")
        eixo.set_xlabel("n")
    eixos[0].set_ylabel("ERT (gerações, escala log)")
    legenda_abaixo(figura, eixos[0])
    figura.suptitle("E1 — Tempo esperado até o ótimo (ERT)", y=1.06)
    salvar(figura, "e1_ert")

    # melhor aptidão média normalizada: (aptidão - n) / k  →  0 = platô, 1 = ótimo
    figura, eixos = plt.subplots(1, len(ks), figsize=(2.3 * len(ks), 2.6), sharey=True)
    for eixo, k in zip(eixos, ks):
        for alg, confs in por_k[k].items():
            eixo.plot([c["n"] for c in confs],
                      [(c["melhor_aptidao"]["media"] - c["n"]) / k for c in confs],
                      marker="o", color=CORES[alg], label=NOMES[alg])
        eixo.set_title(f"k = {k}")
        eixo.set_xscale("log")
        eixo.set_xlabel("n")
    eixos[0].set_ylabel("(melhor aptidão − n) / k")
    legenda_abaixo(figura, eixos[0])
    figura.suptitle("E1 — Melhor aptidão média (0 = ótimo local, 1 = ótimo global)", y=1.06)
    salvar(figura, "e1_melhor_aptidao")


# --------------------------------------------------------------------------
# E2 — dinâmica de uma execução típica
# --------------------------------------------------------------------------

def graficos_e2(r: dict) -> None:
    paineis = [("melhor_aptidao_mediana", "Melhor aptidão (mediana)"),
               ("chi_medio", "χ médio (p_m = χ/n)\nexecuções em andamento"),
               ("especies_media", "Genótipos distintos na pop.\nexecuções em andamento"),
               ("fracao_execucoes_no_otimo", "Fração das execuções\nque já acharam o ótimo")]
    figura, eixos = plt.subplots(len(paineis), 1, figsize=(6.5, 8), sharex=True)
    for eixo, (campo, rotulo) in zip(eixos, paineis):
        for alg, curva in r["curvas_medias"].items():
            pontos = [(p["geracao"], p[campo]) for p in curva if p[campo] is not None]
            eixo.plot(*zip(*pontos), color=CORES[alg], label=NOMES[alg])
        eixo.set_ylabel(rotulo)
    eixos[-1].set_xlabel("Geração")
    eixos[0].legend(loc="lower right")
    p = r["parametros"]
    figura.suptitle(f"E2 — Dinâmica do GA em Jump_k (n = {p['n']}, k = {p['k']}, "
                    f"{p['repeticoes']} execuções)")
    figura.tight_layout()
    salvar(figura, "e2_dinamica")


# --------------------------------------------------------------------------
# E3 — varredura da taxa fixa
# --------------------------------------------------------------------------

def graficos_e3(r: dict) -> None:
    por_n = defaultdict(lambda: defaultdict(list))
    for c in r["configuracoes"]:
        por_n[c["n"]][c["k"]].append(c)
    figura, eixos = plt.subplots(1, len(por_n), figsize=(4 * len(por_n), 3))
    for eixo, (n, por_k) in zip(eixos, sorted(por_n.items())):
        for cor, (k, confs) in zip(CORES_SERIES, sorted(por_k.items())):
            confs.sort(key=lambda c: c["chi"])
            eixo.plot([c["chi"] for c in confs], [c["geracoes_ate_otimo"]["media"] for c in confs],
                      marker="o", color=cor, label=f"k = {k}")
        for chi, texto in ((1.0, "χ=1"), (2.6, "χ=2,6")):
            eixo.axvline(chi, color="#999999", linestyle=":", linewidth=1)
            eixo.text(chi, 1.0, texto, transform=eixo.get_xaxis_transform(), ha="center",
                      va="bottom", color="#666666", fontsize=8)
        eixo.set_yscale("log")
        eixo.set_title(f"n = {n}", pad=14)
        eixo.set_xlabel("χ (taxa de mutação p_m = χ/n)")
        eixo.legend()
    eixos[0].set_ylabel("Gerações até o ótimo (média, log)")
    figura.suptitle("E3 — Efeito de uma taxa de mutação fixa (GA com crossover)", y=1.04)
    salvar(figura, "e3_varredura_taxa")


# --------------------------------------------------------------------------
# E4 — sensibilidade do adaptativo
# --------------------------------------------------------------------------

def graficos_e4(r: dict) -> None:
    por_n = defaultdict(lambda: defaultdict(list))
    for c in r["configuracoes"]:
        por_n[c["n"]][c["chi_max"]].append(c["geracoes_ate_otimo"]["media"])
    figura, eixos = plt.subplots(1, len(por_n), figsize=(4 * len(por_n), 2.8))
    for eixo, (n, por_chi) in zip(eixos, sorted(por_n.items())):
        chis = sorted(por_chi)
        medias = [sum(por_chi[c]) / len(por_chi[c]) for c in chis]
        eixo.fill_between(chis, [min(por_chi[c]) for c in chis], [max(por_chi[c]) for c in chis],
                          color=CORES["adaptativo"], alpha=0.2, linewidth=0,
                          label="faixa entre as 9 combinações\nde fator e paciência")
        eixo.plot(chis, medias, marker="o", color=CORES["adaptativo"], label="média das combinações")
        eixo.set_title(f"n = {n}, k = 4")
        eixo.set_xlabel("χ máximo do GA adaptativo")
        eixo.set_ylim(bottom=0)
    eixos[0].set_ylabel("Gerações até o ótimo (média)")
    eixos[0].legend(loc="upper left")
    figura.suptitle("E4 — Sensibilidade do GA adaptativo aos seus parâmetros", y=1.03)
    salvar(figura, "e4_sensibilidade")


# --------------------------------------------------------------------------
# E5 — papel do crossover
# --------------------------------------------------------------------------

def graficos_e5(r: dict) -> None:
    por_k = defaultdict(lambda: defaultdict(list))
    for c in r["configuracoes"]:
        por_k[c["k"]][(c["algoritmo"], c["pc"])].append(c)
    figura, eixos = plt.subplots(1, len(por_k), figsize=(4 * len(por_k), 3), sharey=True)
    for eixo, (k, series) in zip(eixos, sorted(por_k.items())):
        for (alg, pc), confs in sorted(series.items(), key=lambda s: (-s[0][1], s[0][0] != "tradicional")):
            confs.sort(key=lambda c: c["n"])
            eixo.plot([c["n"] for c in confs], [c["geracoes_ate_otimo"]["media"] for c in confs],
                      marker="o" if pc else "s", linestyle="-" if pc else "--", color=CORES[alg],
                      label=f"{NOMES[alg]}, {'com' if pc else 'sem'} crossover")
        eixo.set_yscale("log")
        eixo.set_title(f"k = {k}")
        eixo.set_xlabel("n")
    eixos[0].set_ylabel("Gerações até o ótimo (média, log)")
    legenda_abaixo(figura, eixos[0], colunas=2)
    figura.suptitle("E5 — Com crossover (pc = 1) contra só mutação (pc = 0)", y=1.03)
    salvar(figura, "e5_crossover")


GERADORES = {
    "e1_comparacao_principal": graficos_e1,
    "e2_dinamica": graficos_e2,
    "e3_varredura_taxa_fixa": graficos_e3,
    "e4_sensibilidade_adaptativo": graficos_e4,
    "e5_papel_crossover": graficos_e5,
}


def main():
    for nome, gerar in GERADORES.items():
        resumo = carregar(nome)
        if resumo is None:
            print(f"(sem resumo para {nome}; ignorado)")
            continue
        gerar(resumo)


if __name__ == "__main__":
    main()
