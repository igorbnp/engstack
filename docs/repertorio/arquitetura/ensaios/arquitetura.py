"""Duas comparações sintéticas independentes. Sem instalações e sem serviços."""
import ast
import json
import sqlite3
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory


def resolve(name, modules):
    # `adaptador.sub` depende de `adaptador`: procura o maior prefixo que é módulo.
    partes = name.split(".")
    for i in range(len(partes), 0, -1):
        candidato = ".".join(partes[:i])
        if candidato in modules:
            return candidato
    return None


def graph(modules):
    edges = {}
    for module, src in modules.items():
        direct = set()
        for node in ast.walk(ast.parse(src)):
            if isinstance(node, ast.Import):
                direct.update(x.name for x in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                # `from pacote import adaptador` importa o módulo pelo nome do alias.
                direct.add(node.module)
                direct.update(f"{node.module}.{x.name}" for x in node.names)
                direct.update(x.name for x in node.names)
        resolved = {resolve(name, modules) for name in direct}
        edges[module] = {r for r in resolved if r and r != module}
    return edges


def path_to(edges, origin, forbidden):
    pending = [(origin, [origin])]
    seen = set()
    while pending:
        node, path = pending.pop(0)
        if node == forbidden:
            return path
        if node not in seen:
            seen.add(node)
            pending.extend((n, path + [n]) for n in sorted(edges[node]))
    return []


def architecture_case(variant):
    mods = {"regra": "def tarifa(n): return n * 4",
            "adaptador": "def fator(): return 4",
            "auxiliar": "import adaptador\ndef fator(): return adaptador.fator()",
            "porta": "import regra\nprint(regra.tarifa(3))"}
    if variant == "direta":
        mods["regra"] = "import adaptador as a\ndef tarifa(n): return n*a.fator()"
    if variant == "transitiva":
        mods["regra"] = "from auxiliar import fator\ndef tarifa(n): return n*fator()"
    with TemporaryDirectory() as tmp:
        for k, v in mods.items():
            (Path(tmp) / (k + ".py")).write_text(v, encoding="utf-8")
        proc = subprocess.run([sys.executable, "-E", "-s", "-S", "-B", "porta.py"], cwd=tmp,
                              capture_output=True, check=True, text=True, timeout=10)
    edges = graph(mods)
    return {"saida": int(proc.stdout), "checagem_direta_aprova": "adaptador" not in edges["regra"],
            "caminho_proibido": path_to(edges, "regra", "adaptador")}


def count_rows(db):
    return [db.execute("select count(*) from " + tab).fetchone()[0] for tab in ("pedidos","caixa")]


def write_order(db, together, interrupt=False):
    def event():
        db.execute("insert or ignore into caixa values (1)")
    def order():
        db.execute("insert or ignore into pedidos values (1)")
    def boundary():
        if interrupt:
            raise InterruptedError("interrupção modelada na fronteira")
    if together:
        with db:
            order()
            boundary()
            event()
    else:
        with db:
            order()
        boundary()
        with db:
            event()


def relay(db, seen, interrupted):
    rows = db.execute("select id from caixa where id not in (select id from enviados)").fetchall()
    for (rid,) in rows:
        seen.append(rid)
        if interrupted:
            return
        with db:
            db.execute("insert into enviados values (?)", (rid,))


def outbox_case(together):
    with TemporaryDirectory() as tmp:
        file = Path(tmp) / "caso.sqlite3"
        db = sqlite3.connect(file)
        try:
            db.executescript("create table pedidos(id integer primary key); "
                             "create table caixa(id integer primary key); "
                             "create table enviados(id integer primary key);")
            try:
                write_order(db, together, interrupt=True)
            except InterruptedError:
                pass
        finally:
            db.close()
        db = sqlite3.connect(file)
        try:
            cut = count_rows(db)
            write_order(db, together)
            write_order(db, together)
            seen = []
            relay(db, seen, True)
            relay(db, seen, False)
            relay(db, seen, False)
            after = count_rows(db)
            # Comparar efeitos reais em consumidores separados: sem e com registro único.
            db.executescript("create table ingenuo(id integer); create table dedup(id integer primary key);")
            with db:
                for rid in seen:
                    db.execute("insert into ingenuo values (?)", (rid,))
                    db.execute("insert or ignore into dedup values (?)", (rid,))
            effects = [db.execute("select count(*) from " + table).fetchone()[0] for table in ("ingenuo","dedup")]
        finally:
            db.close()
    return {"pedido_caixa_apos_corte": cut, "pedido_caixa_apos_retentativa": after,
            "entregas_recebidas": seen, "efeitos_sem_com_dedup": effects}


def run():
    return {"fronteira": {v: architecture_case(v) for v in ("limpa","direta","transitiva")},
            "entrega": {k: outbox_case(v) for k, v in (("dois_commits",False),("transacao_unica",True))}}


if __name__ == "__main__":
    # Bytes com LF explícito: print em modo texto grava CRLF no Windows.
    sys.stdout.buffer.write((json.dumps(run(), ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8"))
