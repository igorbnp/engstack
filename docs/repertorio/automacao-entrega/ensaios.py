"""Três ensaios sintéticos locais. Python >=3.11; sem serviços, rede ou dependências."""
from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import zipfile
from contextlib import closing


def same(actual, expected):
    if actual != expected:
        raise AssertionError(f"recebido {actual!r}; esperado {expected!r}")
    return actual


def archive(entries, date, stable=False):
    buffer = io.BytesIO()
    if stable:
        entries = sorted(entries)
        date = (2000, 1, 1, 0, 0, 0)
    with zipfile.ZipFile(buffer, "w") as z:
        for name, data in entries:
            info = zipfile.ZipInfo(name, date)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, data, compress_type=zipfile.ZIP_STORED)
    return buffer.getvalue()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def rebuild():
    a = (2001, 1, 2, 0, 0, 0)
    b = (2002, 1, 2, 0, 0, 0)
    files = [("carta.txt", b"dois"), ("indice.txt", b"um")]
    rows = [(order, date) for order in (files, files[::-1]) for date in (a, b)]
    raw = [archive(order, date) for order, date in rows]
    fixed = [archive(order, date, True) for order, date in rows]
    for data in raw + fixed:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            same({n: z.read(n) for n in z.namelist()}, dict(files))
    changed = archive([files[0], ("indice.txt", b"tres")], b, True)
    return {"combinacoes": len(rows), "hashes_convencionais": same(len({sha(x) for x in raw}), 4),
            "hashes_normalizados": same(len({sha(x) for x in fixed}), 1),
            "mudanca_conteudo_detectada": same(changed != fixed[0], True), "hash_normalizado": sha(fixed[0])}


class DifferentIntent(Exception):
    pass


def retry(db, key, amount, fail_after_effect=False):
    with closing(sqlite3.connect(db)) as con, con:
        con.execute("BEGIN IMMEDIATE")
        prev = con.execute("SELECT amount,new_total FROM seen WHERE op=?", (key,)).fetchone()
        if prev is not None:
            if prev[0] != amount:
                raise DifferentIntent
            return prev[1]
        con.execute("UPDATE account SET total=total+?", (amount,))
        if fail_after_effect:  # exception before commit: same transaction as receipt
            raise InterruptedError
        total = con.execute("SELECT total FROM account").fetchone()[0]
        con.execute("INSERT INTO seen VALUES(?,?,?)", (key, amount, total))
        return total


def jobs(dest):
    db = dest / "fila.sqlite"
    with closing(sqlite3.connect(db)) as con, con:
        con.executescript("CREATE TABLE account(total INTEGER); INSERT INTO account VALUES(0);"
                          "CREATE TABLE seen(op TEXT PRIMARY KEY,amount INTEGER,new_total INTEGER);")
    try:
        retry(db, "lote-a", 7, fail_after_effect=True)
    except InterruptedError:
        pass
    else:
        raise AssertionError("falha nao injetada")
    with closing(sqlite3.connect(db)) as con:
        same(con.execute("SELECT total FROM account").fetchone()[0], 0)
    first = retry(db, "lote-a", 7)  # commit durável; simular perda só da resposta ao cliente
    second = retry(db, "lote-b", 3)
    replay = retry(db, "lote-a", 7)
    try:
        retry(db, "lote-a", 15)
    except DifferentIntent:
        conflict = True
    else:
        conflict = False
    with closing(sqlite3.connect(db)) as con:
        total = con.execute("SELECT total FROM account").fetchone()[0]
    # Controle negativo: duas tentativas ingênuas efetivamente duplicam um crédito no SQLite.
    with closing(sqlite3.connect(":memory:")) as con, con:
        con.execute("CREATE TABLE naive(total INTEGER)")
        con.execute("INSERT INTO naive VALUES(0)")
        for _ in range(2):
            con.execute("UPDATE naive SET total=total+7")
        naive = con.execute("SELECT total FROM naive").fetchone()[0]
    return {"sem_protecao_total_de_uma_ordem": same(naive, 14), "primeira": same(first, 7),
            "outra_ordem": same(second, 10), "resposta_de_replay": same(replay, first),
            "intencao_divergente_rejeitada": same(conflict, True), "total_final": same(total, 10)}


def consumer(dest):
    code = (b"import sys, zipfile\n"
            b"with zipfile.ZipFile(sys.argv[0]) as z:\n"
            b"    try: total = sum(map(int, z.read('dados.txt').split()))\n"
            b"    except KeyError: sys.exit(6)\n"
            b"print(total)\n")
    date = (2000, 1, 1, 0, 0, 0)
    results = {}
    for name, data, expected in (("bom", b"6 7", (0, "13")),
                                 ("sem_recurso", None, (6, "")),
                                 ("recurso_obsoleto", b"6 6", (0, "12"))):
        entries = [("__main__.py", code)]
        if data is not None:
            entries.append(("dados.txt", data))
        packed = archive(entries, date, True)
        file = dest / f"{name}.pyz"
        file.write_bytes(packed)
        with zipfile.ZipFile(file) as z:
            crc_ok = z.testzip() is None
        proc = subprocess.run([sys.executable, "-I", "-B", str(file)], cwd=dest, timeout=10,
                              capture_output=True, text=True, check=False)
        status, answer = same((proc.returncode, proc.stdout.strip()), expected)
        results[name] = {"bytes_preservados": same(sha(file.read_bytes()) == sha(packed), True),
                         "zip_integro": same(crc_ok, True), "rc": status, "resultado": answer,
                         "efeito_correto": same((status, answer) == (0, "13"), name == "bom")}
    return results


def main():
    with tempfile.TemporaryDirectory() as d:
        out = {"build": rebuild(), "retry": jobs(Path(d)), "consumidor": consumer(Path(d))}
    # Bytes com LF explícito: print em modo texto grava CRLF no Windows.
    sys.stdout.buffer.write((json.dumps(out, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8"))


if __name__ == "__main__":
    main()
