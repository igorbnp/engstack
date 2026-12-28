"""Motor definitivo de memoria local da engstack (stdlib Python 3.11+)."""

from .cli import cli_memoria
from .ficha_tarefa import (
    ESTADOS_TAREFA,
    FichaTarefa,
    carregar_ficha_tarefa,
    ja_executado,
    salvar_ficha_tarefa,
)
from .indice import IndiceMemoria, remover_arquivos_indice, suporta_fts5
from .modelo import (
    ESCOPOS,
    ESTADOS,
    TIPOS,
    ErroConflitoCAS,
    ErroLock,
    ErroMemoria,
    ErroNaoEncontrada,
    ErroQuarentena,
    ErroSegredo,
    ErroValidacao,
    Ficha,
    agora_utc,
    formatar_iso_utc,
    hash_id,
    parse_iso_utc,
    verificar_sem_segredo,
)
from .motor import MotorMemoria

__all__ = [
    "ESCOPOS",
    "ESTADOS",
    "ESTADOS_TAREFA",
    "TIPOS",
    "ErroConflitoCAS",
    "ErroLock",
    "ErroMemoria",
    "ErroNaoEncontrada",
    "ErroQuarentena",
    "ErroSegredo",
    "ErroValidacao",
    "Ficha",
    "FichaTarefa",
    "IndiceMemoria",
    "MotorMemoria",
    "agora_utc",
    "carregar_ficha_tarefa",
    "cli_memoria",
    "formatar_iso_utc",
    "hash_id",
    "ja_executado",
    "parse_iso_utc",
    "remover_arquivos_indice",
    "salvar_ficha_tarefa",
    "suporta_fts5",
    "verificar_sem_segredo",
]
