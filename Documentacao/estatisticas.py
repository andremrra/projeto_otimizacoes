"""Estatísticas usadas na análise (somente biblioteca padrão)."""

import math
import statistics


def resumo(valores: list) -> dict:
    """Média, desvio-padrão, mediana, quartis, mínimo e máximo de uma amostra."""
    if not valores:
        return {"n": 0}
    q1, _, q3 = statistics.quantiles(valores, n=4) if len(valores) > 1 else (valores[0],) * 3
    return {
        "n": len(valores),
        "media": statistics.mean(valores),
        "desvio_padrao": statistics.stdev(valores) if len(valores) > 1 else 0.0,
        "mediana": statistics.median(valores),
        "q1": q1,
        "q3": q3,
        "minimo": min(valores),
        "maximo": max(valores),
    }


def tempo_esperado_ate_sucesso(execucoes: list) -> float | None:
    """ERT (Expected Running Time, Hansen et al. / COCO).

    Total de gerações gastas por todas as execuções (inclusive as que esgotaram o
    orçamento) dividido pelo número de execuções que acharam o ótimo. Penaliza
    falhas sem descartá-las. Retorna None se nenhuma execução teve sucesso.
    """
    sucessos = sum(e["sucesso"] for e in execucoes)
    if sucessos == 0:
        return None
    return sum(e["geracoes"] for e in execucoes) / sucessos


def fisher_exato(sucessos_a: int, total_a: int, sucessos_b: int, total_b: int) -> float:
    """p-valor bilateral do teste exato de Fisher para duas taxas de sucesso.

    Soma as probabilidades (hipergeométricas) de todas as tabelas 2x2 com as
    mesmas margens que sejam tão ou menos prováveis que a observada.
    """
    total = total_a + total_b
    sucessos = sucessos_a + sucessos_b

    def probabilidade(x):
        return math.comb(sucessos, x) * math.comb(total - sucessos, total_a - x) / math.comb(total, total_a)

    p_observada = probabilidade(sucessos_a)
    possiveis = range(max(0, total_a - (total - sucessos)), min(sucessos, total_a) + 1)
    return min(1.0, sum(p for x in possiveis if (p := probabilidade(x)) <= p_observada * (1 + 1e-9)))


def mann_whitney(a: list, b: list) -> dict:
    """Teste U de Mann-Whitney bilateral (aproximação normal, correção de empates).

    Também devolve A12 de Vargha-Delaney: probabilidade de um valor de `a` ser
    maior que um de `b` (0,5 = sem diferença; < 0,5 = `a` tende a ser menor).
    """
    n1, n2 = len(a), len(b)
    combinados = sorted([(v, 0) for v in a] + [(v, 1) for v in b])

    # postos médios (empates recebem a média dos postos)
    postos = [0.0] * len(combinados)
    tamanhos_empates = []
    i = 0
    while i < len(combinados):
        j = i
        while j + 1 < len(combinados) and combinados[j + 1][0] == combinados[i][0]:
            j += 1
        for t in range(i, j + 1):
            postos[t] = (i + j) / 2 + 1
        tamanhos_empates.append(j - i + 1)
        i = j + 1

    soma_postos_a = sum(p for p, (_, grupo) in zip(postos, combinados) if grupo == 0)
    u_a = soma_postos_a - n1 * (n1 + 1) / 2
    a12 = u_a / (n1 * n2)

    n = n1 + n2
    correcao_empates = sum(t ** 3 - t for t in tamanhos_empates) / (n * (n - 1))
    variancia = n1 * n2 / 12 * ((n + 1) - correcao_empates)
    if variancia == 0:
        return {"U": u_a, "z": 0.0, "p_valor": 1.0, "A12": a12}
    z = (u_a - n1 * n2 / 2) / math.sqrt(variancia)
    p_valor = math.erfc(abs(z) / math.sqrt(2))  # bilateral
    return {"U": u_a, "z": z, "p_valor": p_valor, "A12": a12}
