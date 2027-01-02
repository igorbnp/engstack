"""Ficha duravel de tarefa para sobreviver a queda ou troca de modelo sem duplicar efeito."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from .modelo import (
    ErroConflitoCAS,
    ErroMemoria,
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
    # Revisao observada na leitura/ultima gravacao bem-sucedida. Nao faz
    # parte do JSON: e a precondicao CAS local, vinculada ao caminho.
    _origem: Path | None = field(default=None, init=False, repr=False, compare=False)
    _revisao_observada: int | None = field(default=None, init=False, repr=False, compare=False)

    def validar(self) -> None:
        if type(self.versao_esquema) is not int or self.versao_esquema != VERSAO_FICHA_TAREFA:
            raise ErroValidacao("versao de esquema da ficha nao suportada; atualize o Engstack")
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
            verificar_sem_segredo(str(item["chave"]), "efeitos_realizados.chave")
            verificar_sem_segredo(str(item["descricao"]), "efeitos_realizados.descricao")
        for chave_idem, valor_idem in self.idempotencia.items():
            verificar_sem_segredo(str(chave_idem), "idempotencia.chave")
            verificar_sem_segredo(str(valor_idem), "idempotencia.valor")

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
        verificar_sem_segredo(chave, "efeitos_realizados.chave")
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
        versao = dados.get("versao_esquema", VERSAO_FICHA_TAREFA)
        if type(versao) is not int or versao != VERSAO_FICHA_TAREFA:
            raise ErroValidacao("versao de esquema da ficha nao suportada; atualize o Engstack")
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
        for campo_str in ("tarefa", "objetivo", "restricao", "base_git", "estado", "proxima_acao"):
            if not isinstance(dados[campo_str], str):
                raise ErroValidacao(f"campo '{campo_str}' da ficha de tarefa deve ser string")
        if not isinstance(dados["efeitos_realizados"], list):
            raise ErroValidacao("campo 'efeitos_realizados' da ficha de tarefa deve ser lista")
        if not isinstance(dados["idempotencia"], dict):
            raise ErroValidacao("campo 'idempotencia' da ficha de tarefa deve ser objeto")
        atualizado_raw = dados.get("atualizado_em")
        if atualizado_raw is not None and not isinstance(atualizado_raw, str):
            raise ErroValidacao("campo 'atualizado_em' da ficha de tarefa deve ser string")
        ficha = cls(
            tarefa=dados["tarefa"],
            objetivo=dados["objetivo"],
            restricao=dados["restricao"],
            base_git=dados["base_git"],
            estado=dados["estado"],
            proxima_acao=dados["proxima_acao"],
            efeitos_realizados=list(dados["efeitos_realizados"]),
            idempotencia={str(k): str(v) for k, v in dados["idempotencia"].items()},
            revisao=dados.get("revisao", 1),
            atualizado_em=atualizado_raw or formatar_iso_utc(agora_utc()),
            versao_esquema=dados.get("versao_esquema", VERSAO_FICHA_TAREFA),
        )
        ficha.validar()
        return ficha


def ja_executado(ficha: FichaTarefa, chave: str) -> bool:
    return ficha.ja_executado(chave)


def _alvo_ficha(caminho: Path | str) -> Path:
    # Normaliza aliases do diretorio sem seguir o ultimo componente.
    alvo = Path(caminho)
    return alvo.parent.resolve() / alvo.name


def _lock_path(alvo: Path) -> Path:
    return alvo.with_name(f".{alvo.name}.lock")


def _vincular(ficha: FichaTarefa, alvo: Path) -> None:
    ficha._origem = alvo
    ficha._revisao_observada = ficha.revisao


def _salvar_sob_trava(alvo: Path, ficha: FichaTarefa) -> None:
    """Exige a trava do alvo; nunca sobrescreve uma revisao nao observada."""
    dados = ficha.para_dict()
    esperada = ficha._revisao_observada if ficha._origem == alvo else None
    if alvo.is_symlink():
        raise ErroValidacao("ficha de tarefa deve ser um arquivo, nao um link simbolico")
    if alvo.exists():
        if esperada is None:
            raise ErroConflitoCAS("ficha de tarefa ja existe; use ler para recuperar a ficha")
        atual = carregar_ficha_tarefa(alvo)
        if atual.revisao != esperada:
            raise ErroConflitoCAS("conflito de revisao da ficha; releia e reaplique a alteracao")
        if (
            ficha.tarefa != atual.tarefa
            or ficha.efeitos_realizados[:len(atual.efeitos_realizados)] != atual.efeitos_realizados
            or any(ficha.idempotencia.get(k) != v for k, v in atual.idempotencia.items())
        ):
            raise ErroConflitoCAS("alteracao removeria ou modificaria efeitos confirmados; releia a ficha")
        if ficha.revisao < atual.revisao:
            raise ErroConflitoCAS("revisao nao pode retroceder; releia a ficha")
        if dados == atual.para_dict():
            return
        # Preserva a API de carregar, modificar metadados e salvar, mas
        # todas as alteracoes efetivas precisam avancar a revisao CAS.
        if ficha.revisao == atual.revisao:
            dados["revisao"] = atual.revisao + 1
            dados["atualizado_em"] = formatar_iso_utc(agora_utc())
    elif esperada is not None:
        raise ErroConflitoCAS("ficha de tarefa desapareceu; releia antes de tentar novamente")

    conteudo = json.dumps(dados, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    escrever_atomico(alvo, conteudo)
    ficha.revisao = dados["revisao"]
    ficha.atualizado_em = dados["atualizado_em"]
    _vincular(ficha, alvo)


def salvar_ficha_tarefa(caminho: Path | str, ficha: FichaTarefa) -> Path:
    """Cria sem sobrescrever; atualiza por CAS apos carregar a ficha do alvo.

    Um conflito exige releitura e reaplicacao da intencao, nao novo save da
    mesma copia obsoleta. O proprio objeto criado/salvo ganha a base CAS.
    """
    alvo = _alvo_ficha(caminho)
    try:
        with trava_arquivo(_lock_path(alvo)):
            _salvar_sob_trava(alvo, ficha)
    except OSError as exc:
        raise ErroMemoria("falha ao gravar ficha; confira seu estado antes de tentar novamente") from exc
    return Path(caminho)


def registrar_efeito_ficha_tarefa(
    caminho: Path | str, chave: str, descricao: str, *, resultado: str = "ok",
) -> tuple[bool, dict[str, str], int]:
    """Transacao da CLI: le, registra e persiste sob a mesma trava do alvo."""
    alvo = _alvo_ficha(caminho)
    try:
        with trava_arquivo(_lock_path(alvo)):
            if alvo.is_symlink():
                raise ErroValidacao("ficha de tarefa deve ser um arquivo, nao um link simbolico")
            ficha = carregar_ficha_tarefa(alvo)
            novo, reg = ficha.registrar_efeito(chave, descricao, resultado=resultado)
            if novo:
                _salvar_sob_trava(alvo, ficha)
            return novo, reg, ficha.revisao
    except OSError as exc:
        raise ErroMemoria("falha ao registrar efeito; releia a ficha antes de repetir a mesma chave") from exc


def atualizar_ficha_tarefa(
    caminho: Path | str, tarefa: str, *, revisao_esperada: int,
    estado: str | None = None, proxima_acao: str | None = None,
) -> FichaTarefa:
    """Transicao da CLI: le, confere a revisao e persiste sob a mesma trava do alvo."""
    alvo = _alvo_ficha(caminho)
    try:
        with trava_arquivo(_lock_path(alvo)):
            if alvo.is_symlink():
                raise ErroValidacao("ficha de tarefa deve ser um arquivo, nao um link simbolico")
            ficha = carregar_ficha_tarefa(alvo)
            if ficha.tarefa != tarefa:
                raise ErroValidacao(f"o arquivo e da tarefa '{ficha.tarefa}', nao de '{tarefa}'")
            if ficha.revisao != revisao_esperada:
                raise ErroConflitoCAS(
                    f"conflito de revisao: esperada {revisao_esperada}, atual {ficha.revisao}; releia a ficha"
                )
            if estado is not None:
                ficha.estado = estado
            if proxima_acao is not None:
                ficha.proxima_acao = proxima_acao
            _salvar_sob_trava(alvo, ficha)
            return ficha
    except OSError as exc:
        raise ErroMemoria("falha ao atualizar ficha; releia antes de tentar novamente") from exc


def carregar_ficha_tarefa(caminho: Path | str) -> FichaTarefa:
    alvo = _alvo_ficha(caminho)
    if not alvo.is_file():
        raise ErroValidacao(f"ficha de tarefa nao encontrada: {alvo}")
    try:
        dados = json.loads(alvo.read_text(encoding="utf-8-sig"))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise ErroValidacao(f"ficha de tarefa corrompida: {exc}") from exc
    ficha = FichaTarefa.de_dict(dados)
    _vincular(ficha, alvo)
    return ficha
