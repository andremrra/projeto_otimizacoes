"""Lê os resultados brutos e gera os resumos estatísticos e as tabelas do relatório.

Uso:
    python3 analise.py

Entrada: Resultados/brutos/*.json   (gerados por experimentos.py)
Saída:   Resultados/resumos/*.json  e  Resultados/tabelas_relatorio.md
"""

import json
from collections import defaultdict
from pathlib import Path

from estatisticas import fisher_exato, mann_whitney, resumo, tempo_esperado_ate_sucesso

RESULTADOS = Path(__file__).resolve().parent.parent / "Resultados"
BRUTOS = RESULTADOS / "brutos"
RESUMOS = RESULTADOS / "resumos"

NOMES = {"tradicional": "GA tradicional (χ=1)",
         "dang_taxa_alta": "GA Dang taxa alta (χ=2,6)",
         "adaptativo": "GA adaptativo"}


# --------------------------------------------------------------------------
# Funções auxiliares
# --------------------------------------------------------------------------

def carregar(nome: str):
    caminho = BRUTOS / f"{nome}.json"
    return json.loads(caminho.read_text()) if caminho.exists() else None


def salvar(nome: str, conteudo: dict) -> None:
    RESUMOS.mkdir(parents=True, exist_ok=True)
    (RESUMOS / f"{nome}.json").write_text(json.dumps(conteudo, ensure_ascii=False, indent=1))
    print(f"resumo salvo: resumos/{nome}.json")


def agrupar(execucoes: list, *chaves) -> dict:
    """Agrupa execuções pelos valores das chaves indicadas (ordem de aparição preservada)."""
    grupos = defaultdict(list)
    for e in execucoes:
        grupos[tuple(e[c] for c in chaves)].append(e)
    return grupos


def metricas(execucoes: list) -> dict:
    """Métricas de um conjunto de execuções com a mesma configuração."""
    sucessos = [e for e in execucoes if e["sucesso"]]
    return {
        "execucoes": len(execucoes),
        "sucessos": len(sucessos),
        "taxa_sucesso": len(sucessos) / len(execucoes),
        "melhor_aptidao": resumo([e["melhor_aptidao"] for e in execucoes]),
        "geracoes_ate_otimo": resumo([e["geracoes"] for e in sucessos]),
        "avaliacoes_ate_otimo": resumo([e["avaliacoes"] for e in sucessos]),
        "ert_geracoes": tempo_esperado_ate_sucesso(execucoes),
        "geracao_chegada_plato": resumo([e["geracao_chegada_plato"] for e in execucoes
                                         if e["geracao_chegada_plato"] >= 0]),
    }


def comparar(a: list, b: list) -> dict:
    """Testes estatísticos de `a` contra `b`.

    Gerações: Mann-Whitney sobre todas as execuções (as que falharam entram com o
    orçamento esgotado, que é pior que qualquer sucesso). Sucessos: Fisher exato.
    """
    return {
        "geracoes_mann_whitney": mann_whitney([e["geracoes"] for e in a], [e["geracoes"] for e in b]),
        "sucessos_fisher_p_valor": fisher_exato(sum(e["sucesso"] for e in a), len(a),
                                                sum(e["sucesso"] for e in b), len(b)),
    }


def veredito(comparacao: dict, alfa=0.05) -> str:
    """'melhor', 'pior' ou 'empate' para o primeiro grupo da comparação (menos gerações = melhor)."""
    teste = comparacao["geracoes_mann_whitney"]
    if teste["p_valor"] >= alfa:
        return "empate"
    return "melhor" if teste["A12"] < 0.5 else "pior"


def media(valores: list):
    return sum(valores) / len(valores) if valores else None


def fmt(valor, casas=0) -> str:
    if valor is None:
        return "—"
    return f"{valor:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


# --------------------------------------------------------------------------
# Um resumo por experimento
# --------------------------------------------------------------------------

def resumir_e1(dados: dict) -> dict:
    execs = dados["execucoes"]
    configuracoes = [{"n": n, "k": k, "algoritmo": alg, **metricas(grupo)}
                     for (n, k, alg), grupo in agrupar(execs, "n", "k", "algoritmo").items()]

    por_config = agrupar(execs, "n", "k", "algoritmo")
    pares = [("adaptativo", "tradicional"), ("adaptativo", "dang_taxa_alta"),
             ("dang_taxa_alta", "tradicional")]
    comparacoes = []
    for (n, k) in agrupar(execs, "n", "k"):
        for a, b in pares:
            comparacao = comparar(por_config[(n, k, a)], por_config[(n, k, b)])
            comparacoes.append({"n": n, "k": k, "a": a, "b": b, **comparacao,
                                "veredito_para_a": veredito(comparacao)})

    placar = {}
    for a, b in pares:
        vereditos = [c["veredito_para_a"] for c in comparacoes if (c["a"], c["b"]) == (a, b)]
        placar[f"{a}_vs_{b}"] = {v: vereditos.count(v) for v in ("melhor", "empate", "pior")}

    totais = {alg: metricas(grupo) for (alg,), grupo in agrupar(execs, "algoritmo").items()}
    return {"experimento": dados["experimento"], "parametros": dados["parametros"],
            "totais_por_algoritmo": totais, "placar_mann_whitney": placar,
            "configuracoes": configuracoes, "comparacoes": comparacoes}


def resumir_e2(dados: dict) -> dict:
    intervalo = dados["parametros"]["intervalo_historico"]
    curvas = {}
    for (alg,), grupo in agrupar(dados["execucoes"], "algoritmo").items():
        historicos = [e["historico"] for e in grupo]
        ultima = max(h[-1][0] for h in historicos)
        curva = []
        for g in range(0, ultima + intervalo, intervalo):
            # melhor aptidão: depois que uma execução termina, vale o seu último estado;
            # χ e diversidade: média só das execuções ainda em andamento na geração g
            estados = [h[min(g // intervalo, len(h) - 1)] for h in historicos]
            ativos = [h[g // intervalo] for h in historicos if h[-1][0] > g]
            melhores = sorted(s[1] for s in estados)
            curva.append({
                "geracao": g,
                "melhor_aptidao_mediana": melhores[len(melhores) // 2],
                "execucoes_em_andamento": len(ativos),
                "aptidao_media_populacao": media([s[2] for s in ativos]),
                "chi_medio": media([s[3] for s in ativos]),
                "especies_media": media([s[4] for s in ativos]),
                "fracao_execucoes_no_otimo": sum(e["geracoes"] <= g and e["sucesso"] for e in grupo) / len(grupo),
            })
        curvas[alg] = curva
    configuracoes = [{"algoritmo": alg, **metricas(grupo)}
                     for (alg,), grupo in agrupar(dados["execucoes"], "algoritmo").items()]
    return {"experimento": dados["experimento"], "parametros": dados["parametros"],
            "configuracoes": configuracoes, "curvas_medias": curvas}


def resumir_e3(dados: dict) -> dict:
    configuracoes = []
    for (n, k, alg), grupo in agrupar(dados["execucoes"], "n", "k", "algoritmo").items():
        chi = float(alg.removeprefix("fixa_chi_"))
        configuracoes.append({"n": n, "k": k, "chi": chi, **metricas(grupo)})
    melhores = []
    for (n, k), grupo in agrupar(configuracoes, "n", "k").items():
        melhor = min(grupo, key=lambda c: c["geracoes_ate_otimo"]["media"])
        padrao = next(c for c in grupo if c["chi"] == 1.0)
        melhores.append({"n": n, "k": k, "melhor_chi": melhor["chi"],
                         "media_geracoes_melhor_chi": melhor["geracoes_ate_otimo"]["media"],
                         "media_geracoes_chi_1": padrao["geracoes_ate_otimo"]["media"]})
    return {"experimento": dados["experimento"], "parametros": dados["parametros"],
            "melhor_chi_por_problema": melhores, "configuracoes": configuracoes}


def resumir_e4(dados: dict) -> dict:
    configuracoes = []
    for (n, alg), grupo in agrupar(dados["execucoes"], "n", "algoritmo").items():
        fator, chi_max, paciencia = alg.removeprefix("adaptativo_").split("_")
        taxa = {"fator": float(fator[1:]), "chi_max": float(chi_max[3:]),
                "paciencia_relativa": float(paciencia[1:])}
        configuracoes.append({"n": n, "k": grupo[0]["k"], **taxa, **metricas(grupo)})

    # desempenho relativo: média de gerações / melhor média do mesmo n (1,0 = a melhor)
    melhor_por_n = {n: min(c["geracoes_ate_otimo"]["media"] for c in grupo)
                    for (n,), grupo in agrupar(configuracoes, "n").items()}
    for c in configuracoes:
        c["desempenho_relativo"] = c["geracoes_ate_otimo"]["media"] / melhor_por_n[c["n"]]

    chave_parametros = ("fator", "chi_max", "paciencia_relativa")
    ranking = []
    for parametros, grupo in agrupar(configuracoes, *chave_parametros).items():
        ranking.append({**dict(zip(chave_parametros, parametros)),
                        "desempenho_relativo_medio": sum(c["desempenho_relativo"] for c in grupo) / len(grupo),
                        "media_geracoes_por_n": {c["n"]: c["geracoes_ate_otimo"]["media"] for c in grupo}})
    ranking.sort(key=lambda r: r["desempenho_relativo_medio"])
    return {"experimento": dados["experimento"], "parametros": dados["parametros"],
            "ranking_parametros": ranking, "configuracoes": configuracoes}


def resumir_e5(dados: dict) -> dict:
    execs = dados["execucoes"]
    por_config = agrupar(execs, "n", "k", "pc", "algoritmo")
    configuracoes = [{"n": n, "k": k, "pc": pc, "algoritmo": alg, **metricas(grupo)}
                     for (n, k, pc, alg), grupo in por_config.items()]
    comparacoes = []
    for (n, k) in agrupar(execs, "n", "k"):
        for alg in ("tradicional", "adaptativo"):
            comparacao = comparar(por_config[(n, k, 1.0, alg)], por_config[(n, k, 0.0, alg)])
            comparacoes.append({"n": n, "k": k, "a": f"{alg}_pc1", "b": f"{alg}_pc0", **comparacao,
                                "veredito_para_a": veredito(comparacao)})
        for pc in (1.0, 0.0):
            comparacao = comparar(por_config[(n, k, pc, "adaptativo")], por_config[(n, k, pc, "tradicional")])
            comparacoes.append({"n": n, "k": k, "a": f"adaptativo_pc{pc:g}", "b": f"tradicional_pc{pc:g}",
                                **comparacao, "veredito_para_a": veredito(comparacao)})
    return {"experimento": dados["experimento"], "parametros": dados["parametros"],
            "configuracoes": configuracoes, "comparacoes": comparacoes}


# --------------------------------------------------------------------------
# Tabelas em Markdown para o relatório
# --------------------------------------------------------------------------

def tabelas_e1(r: dict) -> list:
    linhas = ["## E1 — Comparação principal (orçamento de 100·n gerações, 100 execuções)", "",
              "Sucessos = execuções que acharam o ótimo; Gerações = média ± desvio das execuções com sucesso; "
              "ERT = gerações totais / sucessos; última coluna = Mann-Whitney das gerações contra o GA tradicional "
              "(melhor/pior = usa significativamente menos/mais gerações, α = 0,05).", "",
              "| n | k | Algoritmo | Sucessos | Melhor aptidão (média) | Gerações até o ótimo | ERT | vs tradicional |",
              "|---|---|---|---|---|---|---|---|"]
    comparacoes = {(c["n"], c["k"], c["a"], c["b"]): c for c in r["comparacoes"]}
    for c in r["configuracoes"]:
        g = c["geracoes_ate_otimo"]
        comp = comparacoes.get((c["n"], c["k"], c["algoritmo"], "tradicional"))
        p = f"{comp['veredito_para_a']} (p={comp['geracoes_mann_whitney']['p_valor']:.2g})" if comp else "—"
        geracoes = f"{fmt(g.get('media'))} ± {fmt(g.get('desvio_padrao'))}" if g["n"] else "—"
        linhas.append(f"| {c['n']} | {c['k']} | {NOMES[c['algoritmo']]} | {c['sucessos']}/{c['execucoes']} | "
                      f"{fmt(c['melhor_aptidao']['media'], 2)} | {geracoes} | {fmt(c['ert_geracoes'])} | {p} |")
    linhas += ["", "### Totais por algoritmo (todas as configurações)", "",
               "| Algoritmo | Sucessos | Taxa de sucesso |", "|---|---|---|"]
    for alg, m in r["totais_por_algoritmo"].items():
        linhas.append(f"| {NOMES[alg]} | {m['sucessos']}/{m['execucoes']} | {fmt(100 * m['taxa_sucesso'], 1)}% |")
    linhas += ["", "### Placar (Mann-Whitney, α = 0,05) nas configurações (n, k)", "",
               "| Comparação | Melhor | Empate | Pior |", "|---|---|---|---|"]
    for par, v in r["placar_mann_whitney"].items():
        a, b = par.split("_vs_")
        linhas.append(f"| {NOMES[a]} vs {NOMES[b]} | {v['melhor']} | {v['empate']} | {v['pior']} |")
    return linhas + [""]


def tabelas_e2(r: dict) -> list:
    linhas = ["## E2 — Dinâmica (n = 200, k = 4)", "",
              "| Algoritmo | Sucessos | Gerações até o platô (mediana) | Gerações até o ótimo (mediana) |",
              "|---|---|---|---|"]
    for c in r["configuracoes"]:
        linhas.append(f"| {NOMES[c['algoritmo']]} | {c['sucessos']}/{c['execucoes']} | "
                      f"{fmt(c['geracao_chegada_plato']['mediana'])} | {fmt(c['geracoes_ate_otimo'].get('mediana'))} |")
    return linhas + [""]


def tabelas_e3(r: dict) -> list:
    linhas = ["## E3 — Varredura da taxa fixa χ (sem limite prático de orçamento)", "",
              "| n | k | Melhor χ | Gerações (média) com melhor χ | Gerações (média) com χ = 1 |", "|---|---|---|---|---|"]
    for m in r["melhor_chi_por_problema"]:
        linhas.append(f"| {m['n']} | {m['k']} | {fmt(m['melhor_chi'], 1)} | "
                      f"{fmt(m['media_geracoes_melhor_chi'])} | {fmt(m['media_geracoes_chi_1'])} |")
    return linhas + [""]


def tabelas_e4(r: dict) -> list:
    ns = sorted({c["n"] for c in r["configuracoes"]})
    linhas = ["## E4 — Sensibilidade do GA adaptativo (k = 4); 1,00 = melhor configuração", "",
              "| Posição | fator | χ máx. | paciência (×n) | Desempenho relativo | "
              + " | ".join(f"Gerações n={n}" for n in ns) + " |",
              "|---|---|---|---|---|" + "---|" * len(ns)]
    for i, p in enumerate(r["ranking_parametros"], 1):
        medias = " | ".join(fmt(p["media_geracoes_por_n"][n]) for n in ns)
        linhas.append(f"| {i} | {fmt(p['fator'], 1)} | {fmt(p['chi_max'], 1)} | {fmt(p['paciencia_relativa'], 1)} | "
                      f"{fmt(p['desempenho_relativo_medio'], 2)} | {medias} |")
    return linhas + [""]


def tabelas_e5(r: dict) -> list:
    linhas = ["## E5 — Papel do crossover (pc = 1 contra pc = 0)", "",
              "| n | k | pc | Algoritmo | Sucessos | Gerações até o ótimo (média) | Gerações (mediana) |",
              "|---|---|---|---|---|---|---|"]
    for c in r["configuracoes"]:
        g = c["geracoes_ate_otimo"]
        linhas.append(f"| {c['n']} | {c['k']} | {fmt(c['pc'])} | {NOMES[c['algoritmo']]} | "
                      f"{c['sucessos']}/{c['execucoes']} | {fmt(g.get('media'))} | {fmt(g.get('mediana'))} |")
    return linhas + [""]


RESUMIDORES = {
    "e1_comparacao_principal": (resumir_e1, tabelas_e1),
    "e2_dinamica": (resumir_e2, tabelas_e2),
    "e3_varredura_taxa_fixa": (resumir_e3, tabelas_e3),
    "e4_sensibilidade_adaptativo": (resumir_e4, tabelas_e4),
    "e5_papel_crossover": (resumir_e5, tabelas_e5),
}


def main():
    linhas = ["# Tabelas para o relatório", "",
              "Geradas automaticamente por `Documentacao/analise.py` a partir de `Resultados/brutos/`.", ""]
    for nome, (resumir, tabelar) in RESUMIDORES.items():
        dados = carregar(nome)
        if dados is None:
            print(f"(sem dados brutos para {nome}; ignorado)")
            continue
        r = resumir(dados)
        salvar(nome, r)
        linhas += tabelar(r)
    (RESULTADOS / "tabelas_relatorio.md").write_text("\n".join(linhas))
    print("tabelas salvas: tabelas_relatorio.md")


if __name__ == "__main__":
    main()
