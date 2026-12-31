"""Normaliza a entrada de uma chamada. Sem mensagens, rede ou tabela de preços."""
from decimal import Decimal
from typing import NamedTuple


class Entrada(NamedTuple):
    total: int
    nova: int
    custo: Decimal | None


def medir(entrada: int, leitura: int, gravacao: int, convencao: str,
          precos_por_milhao=(None, None, None)) -> Entrada:
    """Categorias disjuntas. 'total' inclui cache, 'nova' exclui leitura e gravação."""
    if any(type(n) is not int or n < 0 for n in (entrada, leitura, gravacao)):
        raise ValueError("Contadores ausentes ou inválidos")
    if convencao not in ("total", "nova"):
        raise ValueError("Especifique total ou nova")
    cache = leitura + gravacao
    nova = entrada - cache if convencao == "total" else entrada
    if nova < 0:
        raise ValueError("Cache maior que a entrada total")
    custo = Decimal(0)
    for tokens, tarifa in zip((nova, leitura, gravacao), precos_por_milhao, strict=True):
        if not tokens:
            continue
        if tarifa is None:
            return Entrada(nova + cache, nova, None)
        valor = Decimal(str(tarifa))
        if not valor.is_finite() or valor < 0:
            raise ValueError("Tarifa inválida")
        custo += tokens * valor
    return Entrada(nova + cache, nova, custo / 1_000_000)
