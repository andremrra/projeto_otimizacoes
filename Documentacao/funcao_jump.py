"""Função de teste Jump_k (Jansen e Wegener, 2002), usada por Dang et al. (2018).

Um indivíduo é uma cadeia de n bits. Para ser rápido e simples, ela é guardada
como um inteiro do Python: o bit i do inteiro é o gene i do indivíduo.

    Jump_k(x) = k + |x|  se |x| = n  ou  |x| <= n - k
    Jump_k(x) = n - |x|  caso contrário (o "vale" de largura k)

onde |x| é o número de bits 1. O ótimo global é a cadeia só de uns (aptidão
n + k); os ótimos locais são as cadeias com exatamente n - k uns (aptidão n).
"""


def numero_de_uns(x: int) -> int:
    return x.bit_count()


def jump(x: int, n: int, k: int) -> int:
    uns = numero_de_uns(x)
    if uns == n or uns <= n - k:
        return k + uns
    return n - uns


def aptidao_otima(n: int, k: int) -> int:
    """Aptidão do ótimo global (a cadeia 1^n)."""
    return n + k


def aptidao_plato(n: int, k: int) -> int:
    """Aptidão dos ótimos locais (cadeias com n - k uns)."""
    return n
