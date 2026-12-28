"""Três testemunhas sintéticas; execute com python3 -I -B provar_dados.py."""
import csv
import io
import json
import platform
import shutil
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path


def exigir(condicao, mensagem):
    if not condicao:
        raise RuntimeError(mensagem)


def formatos():
    # Oráculo de uma fonte independente do parser/exportador: ordem não importa.
    origem = {"0001": 120, "0002": 90, "0010": 35}
    cab = "id,centavos\n"
    casos = {
        "fiel_reordenado": "0010,35\n0001,120\n0002,90\n",
        "valores_trocados": "0010,35\n0001,90\n0002,120\n",
        "id_repetido": "0010,35\n0001,120\n0001,90\n",
        "zeros_perdidos": "10,35\n1,120\n2,90\n",
        "total_errado": "0010,35\n0001,120\n0002,91\n",
    }
    esperado = {k: [True, k != "total_errado", k == "fiel_reordenado"] for k in casos}
    medido = {}
    for nome, texto in casos.items():
        r = csv.DictReader(io.StringIO(cab + texto))
        linhas = list(r)
        sintaxe = r.fieldnames == ["id", "centavos"] and all(
            len(x) == 2 and x["id"].isdigit() and x["centavos"].isdigit() for x in linhas)
        pares = [(x["id"], int(x["centavos"])) for x in linhas]
        total = sum(v for _, v in pares) == sum(origem.values())
        testemunha = sorted(pares) == sorted(origem.items())
        medido[nome] = [sintaxe, total, testemunha]
    exigir(medido == esperado, "oráculo CSV divergente")
    return {"colunas": ["forma", "total", "igualdade_por_identidade"], "casos": medido}


def revisoes(pasta):
    resultado = []
    for inicio, delta_a, delta_b in [(10, 3, 6), (101, 9, 2), (0, 11, 1)]:
        for com_cas in [False, True]:
            arq = pasta / ("r-%s-%s.sqlite" % (inicio, com_cas))
            with closing(sqlite3.connect(arq, isolation_level=None)) as a, closing(sqlite3.connect(arq, isolation_level=None)) as b:
                a.execute("CREATE TABLE item(id INTEGER PRIMARY KEY, n INTEGER, rev INTEGER)")
                a.execute("INSERT INTO item VALUES (1, ?, 0)", (inicio,))
                n1, v1 = a.execute("SELECT n,rev FROM item WHERE id=1").fetchone()
                n2, v2 = b.execute("SELECT n,rev FROM item WHERE id=1").fetchone()
                exigir((n1, v1) == (n2, v2), "intercalação não reproduzida")
                sql = "UPDATE item SET n=?,rev=rev+1 WHERE id=1"
                def gravar(c, n, v):
                    return c.execute(sql + (" AND rev=?" if com_cas else ""),
                                     (n, v) if com_cas else (n,)).rowcount
                exigir(gravar(a, n1 + delta_a, v1) == 1, "primeira escrita")
                segunda = gravar(b, n2 + delta_b, v2)
                exigir(segunda == (0 if com_cas else 1), "conflito inesperado")
                if com_cas:
                    n, v = b.execute("SELECT n,rev FROM item WHERE id=1").fetchone()
                    # Reaplicar uma adição é legítimo para ESTE domínio, não para edição arbitrária.
                    exigir(gravar(b, n + delta_b, v) == 1, "releitura não concluiu")
            with closing(sqlite3.connect(arq)) as leitor:
                final, rev = leitor.execute("SELECT n,rev FROM item WHERE id=1").fetchone()
                exigir(rev == 2 and final == inicio + delta_b + (delta_a if com_cas else 0),
                       "perda inesperada")
            resultado.append({"cas": com_cas, "inicio": inicio, "adicoes": [delta_a, delta_b],
                              "segunda_alterou": segunda, "final": final, "revisao_final": rev})
    return resultado


def restauracao(pasta):
    base, ing, boa = [pasta / (x + ".sqlite") for x in ("base", "principal", "backup")]
    with closing(sqlite3.connect(base, isolation_level=None)) as viva:
        exigir(viva.execute("PRAGMA journal_mode=WAL").fetchone() == ("wal",), "WAL indisponível")
        viva.execute("PRAGMA wal_autocheckpoint=0")
        viva.execute("CREATE TABLE obra(id INTEGER PRIMARY KEY, nome TEXT NOT NULL)")
        viva.execute("INSERT INTO obra VALUES(1, 'alfa')")
        exigir(viva.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone() == (0, 0, 0), "checkpoint inicial")
        viva.execute("INSERT INTO obra VALUES(2, 'beta')")
        exigir(Path(str(base) + "-wal").stat().st_size > 32, "fixture não mantém commit no WAL")
        shutil.copyfile(base, ing)  # Contraprova deliberada, somente na fixture.
        with closing(sqlite3.connect(boa)) as dest:
            viva.backup(dest)
    res = {}
    for categoria, copia in (("so_principal", ing), ("api_backup", boa)):
        recuperada = pasta / ("restauro-" + categoria + ".sqlite")
        exigir(not recuperada.exists(), "destino não é novo")
        shutil.copyfile(copia, recuperada)  # As duas cópias já estão fechadas.
        with closing(sqlite3.connect(recuperada, isolation_level=None)) as r:
            integridade = r.execute("PRAGMA integrity_check").fetchone()[0]
            itens = r.execute("SELECT id,nome FROM obra ORDER BY id").fetchall()
            consistente = itens == [(1, "alfa"), (2, "beta")]
            if consistente:
                r.execute("INSERT INTO obra VALUES(3,'gama')")
        with closing(sqlite3.connect(recuperada)) as leitor:
            escrita_persistiu = leitor.execute("SELECT nome FROM obra WHERE id=3").fetchone() == ("gama",)
        res[categoria] = {"integridade": integridade, "linhas_no_restauro": len(itens),
                          "ids_valores_certos": consistente, "uso_pos_restauro": "PASSOU" if escrita_persistiu else "NAO_MEDIDO"}
        exigir(integridade == "ok" and consistente == (categoria == "api_backup")
               and escrita_persistiu == consistente, "testemunha de restauro divergente")
    return res


def main():
    with tempfile.TemporaryDirectory(prefix="prova-dados-") as p:
        out = {"python": platform.python_version(), "sqlite_runtime": sqlite3.sqlite_version,
               "sistema": platform.system(), "arquitetura": platform.machine(),
               "E1_contrato": formatos(), "E2_revisao": revisoes(Path(p)),
               "E3_copia_ativa": restauracao(Path(p)), "resultado": "PASSOU"}
    print(json.dumps(out, sort_keys=True, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
