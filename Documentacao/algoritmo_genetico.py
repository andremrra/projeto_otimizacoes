"""(μ+1) GA de Dang et al. (2018) com taxa de mutação fixa ou adaptativa.

Algoritmo 1 do artigo (GA de estado estacionário):

    P <- μ indivíduos aleatórios
    enquanto o ótimo não estiver em P:
        com probabilidade pc:  z <- mutação(crossover_uniforme(x, y)),  x, y sorteados de P
        senão:                 z <- mutação(x),                          x sorteado de P
        P <- P ∪ {z}
        remove de P um indivíduo de menor aptidão (empates sorteados)

Cada iteração do laço gera um único filho; neste trabalho ela é chamada de
"geração". O número de avaliações da função é μ + gerações.

A taxa de mutação é p_m = χ/n. A única diferença entre o GA tradicional e o
GA adaptativo está em como χ é controlado:

* TaxaFixa:       χ constante (Dang et al. usam χ = 1, a taxa padrão 1/n).
* TaxaAdaptativa: χ começa em χ0; a cada `paciencia` gerações sem melhoria do
                  melhor indivíduo, χ é multiplicado por `fator` (até `chi_max`).
                  Quando o melhor indivíduo melhora, χ volta para χ0.
"""

import math
import random
from dataclasses import dataclass

from funcao_jump import aptidao_otima, jump


# --------------------------------------------------------------------------
# Controle da taxa de mutação
# --------------------------------------------------------------------------

class TaxaFixa:
    """χ constante durante toda a execução."""

    def __init__(self, chi: float):
        self.chi = chi

    def atualizar(self, houve_melhoria: bool) -> None:
        pass


class TaxaAdaptativa:
    """Aumenta χ quando o melhor indivíduo fica `paciencia` gerações sem melhorar."""

    def __init__(self, chi_inicial: float, fator: float, chi_max: float, paciencia: int):
        self.chi_inicial = chi_inicial
        self.fator = fator
        self.chi_max = chi_max
        self.paciencia = paciencia
        self.chi = chi_inicial
        self.geracoes_sem_melhoria = 0

    def atualizar(self, houve_melhoria: bool) -> None:
        if houve_melhoria:
            self.chi = self.chi_inicial
            self.geracoes_sem_melhoria = 0
            return
        self.geracoes_sem_melhoria += 1
        if self.geracoes_sem_melhoria >= self.paciencia:
            self.chi = min(self.chi * self.fator, self.chi_max)
            self.geracoes_sem_melhoria = 0


# --------------------------------------------------------------------------
# Operadores genéticos (indivíduos são inteiros de n bits)
# --------------------------------------------------------------------------

def individuo_aleatorio(n: int, rng: random.Random) -> int:
    return rng.getrandbits(n)


def crossover_uniforme(x: int, y: int, n: int, rng: random.Random) -> int:
    """Cada bit do filho vem de x ou de y com probabilidade 1/2."""
    mascara = rng.getrandbits(n)
    return (x & mascara) | (y & ~mascara)


def mutacao(x: int, n: int, p_m: float, rng: random.Random) -> int:
    """Mutação padrão: cada bit é invertido independentemente com probabilidade p_m.

    Equivalente (e mais rápido): sorteia quantos bits inverter, ~ Binomial(n, p_m),
    e escolhe essas posições sem repetição.
    """
    quantidade = rng.binomialvariate(n, p_m)
    for posicao in rng.sample(range(n), quantidade):
        x ^= 1 << posicao
    return x


# --------------------------------------------------------------------------
# O algoritmo
# --------------------------------------------------------------------------

def tamanho_populacao_padrao(n: int) -> int:
    """μ = ⌈4e·ln n⌉, o valor usado nos experimentos de Dang et al. (2018)."""
    return math.ceil(4 * math.e * math.log(n))


@dataclass
class Resultado:
    sucesso: bool               # encontrou o ótimo global?
    melhor_aptidao: int         # melhor aptidão encontrada
    geracoes: int               # gerações executadas (até o ótimo ou até o limite)
    avaliacoes: int             # avaliações da função = μ + gerações
    geracao_chegada_plato: int  # 1ª geração em que algum indivíduo atingiu aptidão >= n
    chi_final: float            # χ no fim da execução
    historico: list             # [geracao, melhor, media, chi, especies] a cada intervalo


def executar_ga(n: int, k: int, mu: int, taxa, max_geracoes: int, seed,
                pc: float = 1.0, intervalo_historico: int = 0) -> Resultado:
    """Executa uma vez o (μ+1) GA sobre Jump_k.

    taxa:                TaxaFixa ou TaxaAdaptativa (objeto novo a cada execução).
    max_geracoes:        orçamento; a execução para ao achar o ótimo ou ao atingi-lo.
    intervalo_historico: se > 0, registra o estado da população a cada tantas gerações.
    """
    rng = random.Random(seed)
    otimo = aptidao_otima(n, k)

    populacao = [individuo_aleatorio(n, rng) for _ in range(mu)]
    aptidoes = [jump(x, n, k) for x in populacao]
    melhor = max(aptidoes)
    chegada_plato = 0 if melhor >= n else -1
    historico = []

    def registrar(geracao):
        historico.append([geracao, melhor, sum(aptidoes) / mu,
                          round(taxa.chi, 4), len(set(populacao))])

    geracao = 0
    while melhor < otimo and geracao < max_geracoes:
        if intervalo_historico and geracao % intervalo_historico == 0:
            registrar(geracao)
        geracao += 1

        # 1) gera um filho
        p_m = taxa.chi / n
        if rng.random() <= pc:
            pai, mae = rng.choice(populacao), rng.choice(populacao)
            filho = mutacao(crossover_uniforme(pai, mae, n, rng), n, p_m, rng)
        else:
            filho = mutacao(rng.choice(populacao), n, p_m, rng)
        aptidao_filho = jump(filho, n, k)

        # 2) insere o filho e remove um dos piores (empates sorteados)
        populacao.append(filho)
        aptidoes.append(aptidao_filho)
        pior = min(aptidoes)
        indice = rng.choice([i for i, a in enumerate(aptidoes) if a == pior])
        del populacao[indice]
        del aptidoes[indice]

        # 3) atualiza o melhor e a taxa de mutação
        houve_melhoria = aptidao_filho > melhor
        if houve_melhoria:
            melhor = aptidao_filho
            if chegada_plato < 0 and melhor >= n:
                chegada_plato = geracao
        taxa.atualizar(houve_melhoria)

    if intervalo_historico:
        registrar(geracao)

    return Resultado(
        sucesso=melhor == otimo,
        melhor_aptidao=melhor,
        geracoes=geracao,
        avaliacoes=mu + geracao,
        geracao_chegada_plato=chegada_plato,
        chi_final=taxa.chi,
        historico=historico,
    )
