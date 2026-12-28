"""Ficha duravel de tarefa para sobreviver a queda ou troca de modelo sem duplicar efeito."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from .modelo import (
    ErroValidacao,
    agora_utc,
    escrever_atomico,
    formatar_iso_utc,
    trava_arquivo,
    verificar_sem_segredo,
)

VERSAO_FICHA_TAREFA = 1
ESTADOS_TAREFA = ("pendente", "em_andamento", "bloqueada", "concluida", "falhou", "cancelada")


@dataclass
class FichaTarefa:
    tarefa: str
    objetivo: str
    restricao: str
    base_git: str
    estado: str
    proxima_acao: str
    efeitos_realizados: list[dict[str, str]] = field(default_factory=list)
    idempotencia: dict[str, str] = field(default_factory=dict)
    revisao: int = 1
    atualizado_em: str = field(default_factory=lambda: formatar_iso_utc(agora_utc()))
    versao_esquema: int = VERSAO_FICHA_TAREFA

    def validar(self) -> None:
        for campo in ("tarefa", "objetivo", "restricao", "base_git", "proxima_acao"):
            valor = getattr(self, campo)
            if not isinstance(valor, str) or not valor.strip():
                raise ErroValidacao(f"campo obrigatorio '{campo}' vazio na ficha de tarefa")
            verificar_sem_segredo(valor, campo)
        if self.estado not in ESTADOS_TAREFA:
            raise ErroValidacao(f"estado invalido '{self.estado}' (use {', '.join(ESTADOS_TAREFA)})")
        if isinstance(self.revisao, bool) or not isinstance(self.revisao, int) or self.revisao < 1:
            raise ErroValidacao("revisao deve ser inteiro >= 1")
        if not isinstance(self.efeitos_realizados, list):
            raise ErroValidacao("efeitos_realizados deve ser uma lista")
        if not isinstance(self.idempotencia, dict):
            raise ErroValidacao("idempotencia deve ser um objeto chave -> estado/registro")
        for item in self.efeitos_realizados:
            if not isinstance(item, dict) or not item.get("chave") or not item.get("descricao"):
                raise ErroValidacao("cada efeito deve conter 'chave' e 'descricao'")
            verificar_sem_segredo(str(item["descricao"]), "efeitos_realizados.descricao")

    def ja_executado(self, chave: str) -> bool:
        return chave in self.idempotencia

    def registrar_efeito(
        self,
        chave: str,
        descricao: str,
        *,
        resultado: str = "ok",
        agora: datetime | None = None,
    ) -> tuple[bool, dict[str, str]]:
        """Registra um efeito de forma idempotente.

        Retorna (True, registro) se foi registrado agora, ou (False, existente) se ja existia.
        """
        if not chave.strip() or not descricao.strip():
            raise ErroValidacao("chave e descricao do efeito sao obrigatorias")
        verificar_sem_segredo(descricao, "efeitos_realizados.descricao")
        verificar_sem_segredo(resultado, "efeitos_realizados.resultado")
        for existente in self.efeitos_realizados:
            if existente.get("chave") == chave:
                return False, existente
        if chave in self.idempotencia:
            return False, {"chave": chave, "descricao": descricao, "resultado": self.idempotencia[chave]}
        instante = formatar_iso_utc(agora or agora_utc())
        registro = {
            "chave": chave,
            "descricao": descricao,
            "executado_em": instante,
            "resultado": resultado,
        }
        self.efeitos_realizados.append(registro)
        self.idempotencia[chave] = resultado
        self.atualizado_em = instante
        self.revisao += 1
        return True, registro

    def para_dict(self) -> dict[str, Any]:
        self.validar()
        return {
            "versao_esquema": self.versao_esquema,
            "tarefa": self.tarefa,
            "objetivo": self.objetivo,
            "restricao": self.restricao,
            "base_git": self.base_git,
            "estado": self.estado,
            "proxima_acao": self.proxima_acao,
            "efeitos_realizados": self.efeitos_realizados,
            "idempotencia": dict(sorted(self.idempotencia.items())),
            "revisao": self.revisao,
            "atualizado_em": self.atualizado_em,
        }

    @classmethod
    def de_dict(cls, dados: dict[str, Any]) -> "FichaTarefa":
        if not isinstance(dados, dict):
            raise ErroValidacao("ficha de tarefa invalida (esperado objeto JSON)")
        obrigatorios = (
            "tarefa",
            "objetivo",
            "restricao",
            "base_git",
            "estado",
            "proxima_acao",
            "efeitos_realizados",
            "idempotencia",
        )
        faltando = [c for c in obrigatorios if c not in dados]
        if faltando:
            raise ErroValidacao(f"campos obrigatorios ausentes na ficha de tarefa: {', '.join(faltando)}")
        ficha = cls(
            tarefa=str(dados["tarefa"]),
            objetivo=str(dados["objetivo"]),
            restricao=str(dados["restricao"]),
            base_git=str(dados["base_git"]),
            estado=str(dados["estado"]),
            proxima_acao=str(dados["proxima_acao"]),
            efeitos_realizados=list(dados["efeitos_realizados"]),
            idempotencia={str(k): str(v) for k, v in dados["idempotencia"].items()},
            revisao=int(dados.get("revisao", 1)),
            atualizado_em=str(dados.get("atualizado_em") or formatar_iso_utc(agora_utc())),
            versao_esquema=int(dados.get("versao_esquema", VERSAO_FICHA_TAREFA)),
        )
        ficha.validar()
        return ficha


def ja_executado(ficha: FichaTarefa, chave: str) -> bool:
    return ficha.ja_executado(chave)


def salvar_ficha_tarefa(caminho: Path | str, ficha: FichaTarefa) -> Path:
    alvo = Path(caminho)
    conteudo = json.dumps(ficha.para_dict(), ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    lock_path = alvo.with_name(f".{alvo.name}.lock")
    with trava_arquivo(lock_path):
        escrever_atomico(alvo, conteudo)
    return alvo


def carregar_ficha_tarefa(caminho: Path | str) -> FichaTarefa:
    alvo = Path(caminho)
    if not alvo.is_file():
        raise ErroValidacao(f"ficha de tarefa nao encontrada: {alvo}")
    try:
        dados = json.loads(alvo.read_text(encoding="utf-8-sig"))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise ErroValidacao(f"ficha de tarefa corrompida: {exc}") from exc
    return FichaTarefa.de_dict(dados)
