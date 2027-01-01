"""Indice SQLite local descartavel e reconstruivel (FTS5 com fallback textual).

Indices sao FISICAMENTE SEPARADOS por escopo/nivel de confianca:
projeto e privado nunca dividem o mesmo arquivo SQLite.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import sqlite3
import tempfile
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Any

from .modelo import ErroValidacao, Ficha, agora_utc, formatar_iso_utc, hash_id, parse_iso_utc

VERSAO_ESQUEMA = "2"
# Letras/digitos Unicode, excluindo underscore como separador.
_TOKEN_RE = re.compile(r"[^\W_]+", re.UNICODE)


def normalizar_texto(texto: str) -> str:
    sem_acento = "".join(
        c for c in unicodedata.normalize("NFKD", texto.casefold()) if not unicodedata.combining(c)
    )
    return sem_acento


def tokenizar(texto: str) -> list[str]:
    return _TOKEN_RE.findall(normalizar_texto(texto))


# Palavras que quem pergunta usa e quem anota nao: exigi-las zerava a busca.
_VAZIAS = frozenset(
    "a ao aos as ate com como da das de dela dele deles do dos e ela elas ele eles em entre era essa esse esta "
    "este eu foi ha isso isto ja la mais mas me mesmo meu minha muito na nao nas nem no nos o onde os ou para "
    "pela pelas pelo pelos por porque pra pro qual quais quando que quem se sem ser seu sua sobre tem tenho ter "
    "um uma uns umas usar uso devo deve pode posso preciso fazer faz qualquer "
    "the of to in is are for and or how what which do does with on it be can i we".split()
)
_PLURAIS = (("oes", "ao"), ("aes", "ao"), ("ais", "al"), ("eis", "el"), ("ois", "ol"), ("ns", "m"),
            ("res", "r"), ("zes", "z"))
_SUFIXOS = tuple(sorted(
    ("amento", "imento", "mente", "ando", "endo", "indo", "aram", "eram", "iram", "ador",
     "ado", "ada", "ido", "ida", "ava", "ar", "er", "ir", "am", "em", "ou", "a", "e", "o"),
    key=len, reverse=True,
))


def radical(token: str) -> str:
    """Radical leve de portugues: junta plural, genero e flexao comum, sem dicionario."""
    if not token.isascii() or not token.isalpha() or len(token) < 4:
        return token
    base = token
    for fim, troca in _PLURAIS:
        if base.endswith(fim) and len(base) - len(fim) >= 2:
            base = base[: -len(fim)] + troca
            break
    else:
        if base.endswith("s") and not base.endswith("ss"):
            base = base[:-1]
    if base.endswith(("acao", "icao")) and len(base) >= 7:
        return base[:-4]
    if base.endswith("ao"):
        return base[:-2] if len(base) >= 6 else base
    for fim in _SUFIXOS:
        if base.endswith(fim) and len(base) - len(fim) >= 3:
            return base[: -len(fim)]
    return base


def radicais(texto: str) -> list[str]:
    tokens = tokenizar(texto)
    uteis = [t for t in tokens if t not in _VAZIAS] or tokens
    return list(dict.fromkeys(radical(t) for t in uteis))


def _peso_do_termo(termo: str, presentes: set[str]) -> float:
    if termo in presentes:
        return 1.0
    if len(termo) >= 4 and any(p.startswith(termo) or (len(p) >= 4 and termo.startswith(p)) for p in presentes):
        return 0.7
    return 0.0


def suporta_fts5() -> bool:
    """Detecta suporte real a SQLite FTS5 em runtime."""
    conn = sqlite3.connect(":memory:")
    try:
        conn.execute("CREATE VIRTUAL TABLE _teste_fts5 USING fts5(a)")
        conn.execute("INSERT INTO _teste_fts5(a) VALUES ('ok')")
        row = conn.execute("SELECT a FROM _teste_fts5 WHERE _teste_fts5 MATCH 'ok'").fetchone()
        return row is not None and row[0] == "ok"
    except sqlite3.OperationalError:
        return False
    finally:
        conn.close()


def remover_arquivos_indice(caminho_db: Path) -> list[str]:
    """Remove o banco de indice e quaisquer arquivos WAL/SHM/journal associados."""
    removidos: list[str] = []
    for sufixo in ("", "-wal", "-shm", "-journal"):
        alvo = Path(str(caminho_db) + sufixo)
        if alvo.exists():
            alvo.unlink()
            removidos.append(alvo.name)
    return removidos


def _remover_auxiliares_indice(caminho_db: Path) -> list[str]:
    """Remove apenas arquivos auxiliares WAL/SHM/journal sem apagar o arquivo principal."""
    removidos: list[str] = []
    for sufixo in ("-wal", "-shm", "-journal"):
        alvo = Path(str(caminho_db) + sufixo)
        if alvo.exists():
            alvo.unlink()
            removidos.append(alvo.name)
    return removidos


def _sha256_texto(texto: str) -> str:
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def _detectar_conflitos(linhas: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Detecta conflitos entre fichas ativas (mesmo titulo+tipo, mesmo substitui, cadeia pendente)."""
    conflitos: list[dict[str, Any]] = []
    ativas = [item for item in linhas if item["estado"] == "ativa"]
    ids_ativas = {item["id"] for item in ativas}

    # 1) Ficha ativa que declara 'substitui' outra ficha que ainda esta ativa
    for item in ativas:
        alvo = item.get("substitui")
        if alvo and alvo in ids_ativas:
            conflitos.append(
                {
                    "tipo": "substituicao_pendente",
                    "ids": sorted([item["id"], alvo]),
                    "detalhe": f"'{item['id']}' declara substituir '{alvo}', mas ambas estao ativas",
                }
            )

    # 2) Duas fichas ativas substituindo o mesmo id
    por_substitui: dict[str, list[str]] = {}
    for item in ativas:
        alvo = item.get("substitui")
        if alvo:
            por_substitui.setdefault(alvo, []).append(item["id"])
    for alvo, ids in por_substitui.items():
        if len(ids) > 1:
            conflitos.append(
                {
                    "tipo": "substituicao_concorrente",
                    "ids": sorted(ids),
                    "detalhe": f"multiplas fichas ativas substituem '{alvo}'",
                }
            )

    # 3) Mesmo (tipo, titulo normalizado) em fichas ativas distintas
    por_titulo: dict[tuple[str, str], list[str]] = {}
    for item in ativas:
        titulo_norm = normalizar_texto(item.get("titulo") or "").strip()
        if titulo_norm:
            por_titulo.setdefault((item["tipo"], titulo_norm), []).append(item["id"])
    for (tipo, _titulo), ids in por_titulo.items():
        if len(ids) > 1:
            conflitos.append(
                {
                    "tipo": "titulo_duplicado",
                    "ids": sorted(ids),
                    "detalhe": f"fichas ativas do tipo '{tipo}' compartilham o mesmo titulo",
                }
            )
    return conflitos


class IndiceMemoria:
    """Indice descartavel por escopo (FTS5 se disponivel, senao busca textual pura)."""

    def __init__(self, caminho_db: Path, escopo: str, *, forcar_sem_fts5: bool = False) -> None:
        self.caminho_db = Path(caminho_db)
        self.escopo = escopo
        self.forcar_sem_fts5 = forcar_sem_fts5
        self._fts5_disponivel = False if forcar_sem_fts5 else suporta_fts5()

    @property
    def modo(self) -> str:
        return "fts5" if self._fts5_disponivel else "textual"

    def existe(self) -> bool:
        return self.caminho_db.is_file()

    def _conectar(self, caminho: Path | None = None, *, readonly: bool = False) -> sqlite3.Connection:
        alvo = caminho or self.caminho_db
        if readonly:
            uri = f"{alvo.resolve().as_uri()}?mode=ro"
            conn = sqlite3.connect(uri, uri=True, timeout=10.0)
        else:
            alvo.parent.mkdir(parents=True, exist_ok=True)
            conn = sqlite3.connect(str(alvo), timeout=10.0)
        conn.row_factory = sqlite3.Row
        return conn

    def _criar_esquema(self, conn: sqlite3.Connection, usar_fts5: bool) -> None:
        conn.execute("PRAGMA journal_mode=DELETE")
        conn.execute("PRAGMA synchronous=FULL")
        conn.execute("CREATE TABLE meta (chave TEXT PRIMARY KEY, valor TEXT NOT NULL)")
        conn.execute(
            """
            CREATE TABLE fichas (
                id TEXT PRIMARY KEY,
                escopo TEXT NOT NULL,
                tipo TEXT NOT NULL,
                estado TEXT NOT NULL,
                origem TEXT NOT NULL,
                criado_em TEXT NOT NULL,
                revisao INTEGER NOT NULL,
                revisar_em TEXT,
                substitui TEXT,
                titulo TEXT NOT NULL,
                tags TEXT NOT NULL,
                corpo TEXT NOT NULL,
                caminho TEXT NOT NULL,
                sha256_conteudo TEXT NOT NULL
            )
            """
        )
        if usar_fts5:
            conn.execute(
                """
                CREATE VIRTUAL TABLE fichas_fts USING fts5(
                    id UNINDEXED,
                    titulo,
                    tags,
                    corpo,
                    origem,
                    tokenize='unicode61 remove_diacritics 2'
                )
                """
            )

    def reconstruir(
        self,
        fichas: list[Ficha],
        caminhos: dict[str, str] | None = None,
        *,
        geracao: int = 0,
        impressao: str = "",
        ignoradas: list[str] | None = None,
    ) -> dict[str, Any]:
        """Reconstroi o indice do zero em arquivo temporario limpo e substitui atomicamente.

        Remove qualquer WAL/SHM/journal antigo antes da troca para nao reter bytes apagados.
        """
        caminhos = caminhos or {}
        self.caminho_db.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_nome = tempfile.mkstemp(
            prefix=f".{self.caminho_db.stem}.",
            suffix=".sqlite3.tmp",
            dir=str(self.caminho_db.parent),
        )
        os.close(fd)
        tmp_path = Path(tmp_nome)
        usar_fts5 = self._fts5_disponivel
        try:
            conn = self._conectar(tmp_path)
            try:
                self._criar_esquema(conn, usar_fts5)
                agora_iso = formatar_iso_utc(agora_utc())
                modo = "fts5" if usar_fts5 else "textual"
                conn.executemany(
                    "INSERT INTO meta(chave, valor) VALUES (?, ?)",
                    [
                        ("escopo", self.escopo),
                        ("modo", modo),
                        ("versao_esquema", VERSAO_ESQUEMA),
                        ("atualizado_em", agora_iso),
                        ("geracao", str(geracao)),
                        ("geracao_tombstones", str(geracao)),
                        ("impressao_fichas", impressao),
                        ("ignoradas", json.dumps(ignoradas or [])),
                    ],
                )
                for ficha in sorted(fichas, key=lambda f: f.id):
                    if ficha.escopo != self.escopo:
                        raise ValueError(f"ficha '{ficha.id}' pertence a escopo '{ficha.escopo}', nao '{self.escopo}'")
                    tags_txt = " ".join(ficha.tags)
                    digest = _sha256_texto(ficha.para_markdown())
                    caminho_txt = caminhos.get(ficha.id, "")
                    conn.execute(
                        """
                        INSERT INTO fichas(
                            id, escopo, tipo, estado, origem, criado_em, revisao,
                            revisar_em, substitui, titulo, tags, corpo, caminho, sha256_conteudo
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            ficha.id,
                            ficha.escopo,
                            ficha.tipo,
                            ficha.estado,
                            ficha.origem,
                            ficha.criado_em,
                            ficha.revisao,
                            ficha.revisar_em,
                            ficha.substitui,
                            ficha.titulo,
                            tags_txt,
                            ficha.corpo,
                            caminho_txt,
                            digest,
                        ),
                    )
                    if usar_fts5:
                        conn.execute(
                            "INSERT INTO fichas_fts(id, titulo, tags, corpo, origem) VALUES (?, ?, ?, ?, ?)",
                            (ficha.id, ficha.titulo, tags_txt, ficha.corpo, ficha.origem),
                        )
                conn.commit()
            finally:
                conn.close()

            # Limpa auxiliares WAL/SHM/journal e troca o arquivo principal atomicamente (sem janela sem indice)
            _remover_auxiliares_indice(self.caminho_db)
            os.replace(tmp_path, self.caminho_db)
            _remover_auxiliares_indice(self.caminho_db)
            remover_arquivos_indice(Path(str(tmp_path)))
        except Exception:
            for sufixo in ("", "-wal", "-shm", "-journal"):
                Path(str(tmp_path) + sufixo).unlink(missing_ok=True)
            raise
        return {"modo": self.modo, "total_fichas": len(fichas), "geracao": geracao}

    def ler_meta(self) -> dict[str, str]:
        if not self.existe():
            return {}
        conn = self._conectar(readonly=True)
        try:
            rows = conn.execute("SELECT chave, valor FROM meta").fetchall()
            return {r["chave"]: r["valor"] for r in rows}
        except sqlite3.Error:
            return {}
        finally:
            conn.close()

    def _linha_para_dict(self, row: sqlite3.Row, score: float = 0.0) -> dict[str, Any]:
        return {
            "id": row["id"],
            "escopo": row["escopo"],
            "tipo": row["tipo"],
            "estado": row["estado"],
            "origem": row["origem"],
            "criado_em": row["criado_em"],
            "revisao": int(row["revisao"]),
            "revisar_em": row["revisar_em"],
            "substitui": row["substitui"],
            "titulo": row["titulo"],
            "tags": row["tags"].split() if row["tags"] else [],
            "corpo": row["corpo"],
            "score": round(score, 4),
        }

    def _filtrar_tempo_e_estado(
        self,
        itens: list[dict[str, Any]],
        agora: datetime,
        *,
        tipos: tuple[str, ...] | None = None,
        incluir_inativas: bool = False,
    ) -> list[dict[str, Any]]:
        filtrados: list[dict[str, Any]] = []
        for item in itens:
            if tipos and item["tipo"] not in tipos:
                continue
            if not incluir_inativas:
                if item["estado"] != "ativa":
                    continue
                if item["revisar_em"] is not None:
                    if parse_iso_utc(item["revisar_em"]) <= agora:
                        continue
            filtrados.append(item)
        return filtrados

    def _buscar_fts5(self, conn: sqlite3.Connection, tokens: list[str]) -> list[tuple[sqlite3.Row, float]]:
        match_expr = " AND ".join(f'"{t}"*' for t in tokens)
        rows = conn.execute(
            """
            SELECT f.*, bm25(fichas_fts, 0.0, 4.0, 2.0, 1.0, 0.5) AS rank_bm25
            FROM fichas_fts
            JOIN fichas f ON f.id = fichas_fts.id
            WHERE fichas_fts MATCH ?
            ORDER BY rank_bm25 ASC, f.criado_em DESC, f.id ASC
            """,
            (match_expr,),
        ).fetchall()
        # bm25 menor = mais relevante; convertemos para score positivo crescente
        return [(r, float(-r["rank_bm25"])) for r in rows]

    def _buscar_textual(self, conn: sqlite3.Connection, tokens: list[str]) -> list[tuple[sqlite3.Row, float]]:
        rows = conn.execute("SELECT * FROM fichas ORDER BY criado_em DESC, id ASC").fetchall()
        ranqueados: list[tuple[sqlite3.Row, float]] = []
        for row in rows:
            t_titulo = normalizar_texto(row["titulo"])
            t_tags = normalizar_texto(row["tags"])
            t_corpo = normalizar_texto(row["corpo"])
            t_origem = normalizar_texto(row["origem"])
            combinado = " ".join((t_titulo, t_tags, t_corpo, t_origem))
            if not all(tok in combinado for tok in tokens):
                continue
            score = 0.0
            for tok in tokens:
                score += 4.0 * t_titulo.count(tok)
                score += 2.0 * t_tags.count(tok)
                score += 1.0 * t_corpo.count(tok)
                score += 0.5 * t_origem.count(tok)
            ranqueados.append((row, score))
        ranqueados.sort(key=lambda pair: (-pair[1], pair[0]["id"]))
        return ranqueados

    def _buscar_por_radical(self, linhas: list[dict[str, Any]], consulta: str) -> list[dict[str, Any]]:
        """Segunda tentativa, so quando nenhuma ficha tem todas as palavras.

        Aceita flexao e acerto parcial. Termo raro vale mais; fica quem alcanca
        ao menos metade da melhor pontuacao.
        """
        termos = radicais(consulta)
        if not termos or not linhas:
            return []
        campos = (("titulo", 4.0), ("tags", 2.0), ("corpo", 1.0), ("origem", 0.5))
        preparadas = [
            (linha, [(set(radicais(" ".join(linha["tags"]) if c == "tags" else linha[c] or "")), p) for c, p in campos])
            for linha in linhas
        ]
        achados: list[dict[str, Any]] = []
        acertos: list[tuple[dict[str, Any], dict[str, float]]] = []
        for linha, conjuntos in preparadas:
            por_termo = {}
            for termo in termos:
                melhor = max(_peso_do_termo(termo, presentes) * (1 + peso / 8) for presentes, peso in conjuntos)
                if melhor:
                    por_termo[termo] = melhor
            if por_termo:
                acertos.append((linha, por_termo))
        frequencia = {t: sum(t in a for _, a in acertos) for t in termos}
        for linha, por_termo in acertos:
            score = sum(v * math.log(1 + len(linhas) / frequencia[t]) for t, v in por_termo.items())
            achados.append({**linha, "score": round(score, 4), "termos_achados": len(por_termo)})
        if not achados:
            return []
        corte = max(a["score"] for a in achados) / 2
        achados = [a for a in achados if a["score"] >= corte]
        achados.sort(key=lambda a: (-a["score"], a["id"]))
        return achados

    def buscar(
        self,
        consulta: str,
        *,
        agora: datetime,
        tipos: tuple[str, ...] | None = None,
        incluir_inativas: bool = False,
        limite: int = 20,
        geracao_tombstones_esperada: int | None = None,
        hashes_bloqueados: set[str] | frozenset[str] | None = None,
    ) -> dict[str, Any]:
        if not self.existe():
            return {"modo_indice": self.modo, "correspondencia": "nenhuma", "resultados": [], "conflitos": [], "total": 0}
        conn = self._conectar(readonly=True)
        try:
            try:
                meta = dict(conn.execute("SELECT chave, valor FROM meta").fetchall())
            except sqlite3.Error as exc:
                raise ErroValidacao(
                    f"indice SQLite do escopo '{self.escopo}' sem tabela meta valida"
                ) from exc
            versao_db = meta.get("versao_esquema")
            if versao_db != VERSAO_ESQUEMA:
                raise ErroValidacao(
                    f"integridade do indice violada: versao_esquema no SQLite "
                    f"'{versao_db}' diverge de '{VERSAO_ESQUEMA}'"
                )
            escopo_db = meta.get("escopo")
            if escopo_db != self.escopo:
                raise ErroValidacao(
                    f"integridade do indice violada: escopo no SQLite '{escopo_db}' diverge de '{self.escopo}'"
                )
            if geracao_tombstones_esperada is not None:
                geracao_db_raw = meta.get("geracao_tombstones")
                esperada_str = str(int(geracao_tombstones_esperada))
                if geracao_db_raw != esperada_str:
                    raise ErroValidacao(
                        f"integridade do indice violada: geracao_tombstones no SQLite "
                        f"'{geracao_db_raw}' diverge da esperada '{esperada_str}'"
                    )
            modo_db = meta.get("modo", "textual")
            tokens = tokenizar(consulta or "")

            todas_rows = conn.execute("SELECT * FROM fichas").fetchall()
            for r in todas_rows:
                if r["escopo"] != self.escopo:
                    raise ErroValidacao(
                        f"integridade do indice violada: linha com escopo '{r['escopo']}' no indice '{self.escopo}'"
                    )
            todas_ativas = self._filtrar_tempo_e_estado(
                [self._linha_para_dict(r) for r in todas_rows],
                agora,
                incluir_inativas=False,
            )
            if hashes_bloqueados:
                todas_ativas = [item for item in todas_ativas if hash_id(item["id"]) not in hashes_bloqueados]
            conflitos_globais = _detectar_conflitos(todas_ativas)

            modo_efetivo = modo_db
            if not tokens:
                # Somente uma consulta deliberadamente vazia lista tudo. Texto
                # nao vazio sem termos (pontuacao, simbolos) nao tem matches.
                if (consulta or "").strip():
                    candidatos = []
                else:
                    rows = conn.execute("SELECT * FROM fichas ORDER BY criado_em DESC, id ASC").fetchall()
                    candidatos = [self._linha_para_dict(r, 0.0) for r in rows]
            elif modo_db == "fts5" and self._fts5_disponivel:
                try:
                    pares = self._buscar_fts5(conn, tokens)
                except sqlite3.OperationalError:
                    modo_efetivo = "textual"
                    pares = self._buscar_textual(conn, tokens)
                candidatos = [self._linha_para_dict(r, sc) for r, sc in pares]
            else:
                modo_efetivo = "textual"
                pares = self._buscar_textual(conn, tokens)
                candidatos = [self._linha_para_dict(r, sc) for r, sc in pares]
        finally:
            conn.close()

        filtrados = self._filtrar_tempo_e_estado(
            candidatos,
            agora,
            tipos=tipos,
            incluir_inativas=incluir_inativas,
        )
        if hashes_bloqueados:
            filtrados = [item for item in filtrados if hash_id(item["id"]) not in hashes_bloqueados]
        correspondencia = "completa" if filtrados else "nenhuma"
        if tokens and not filtrados:
            universo = self._filtrar_tempo_e_estado(
                [self._linha_para_dict(r) for r in todas_rows], agora, tipos=tipos, incluir_inativas=incluir_inativas
            )
            if hashes_bloqueados:
                universo = [item for item in universo if hash_id(item["id"]) not in hashes_bloqueados]
            filtrados = self._buscar_por_radical(universo, consulta)
            if filtrados:
                total_termos = len(radicais(consulta))
                todos = all(item.pop("termos_achados") == total_termos for item in filtrados)
                correspondencia = "flexao" if todos else "parcial"
        ids_relevantes = {item["id"] for item in filtrados}
        conflitos = [
            c for c in conflitos_globais if any(fid in ids_relevantes for fid in c["ids"])
        ]
        return {
            "modo_indice": modo_efetivo,
            "correspondencia": correspondencia,
            "resultados": filtrados[: max(0, limite)],
            "conflitos": conflitos,
            "total": len(filtrados),
        }

    def listar_hashes(self) -> dict[str, str]:
        if not self.existe():
            return {}
        conn = self._conectar(readonly=True)
        try:
            rows = conn.execute("SELECT id, sha256_conteudo FROM fichas").fetchall()
            return {r["id"]: r["sha256_conteudo"] for r in rows}
        except sqlite3.Error:
            return {}
        finally:
            conn.close()
