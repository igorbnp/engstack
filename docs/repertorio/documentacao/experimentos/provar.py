"""Rodar: python3 -B provar.py. Sem rede, pacotes, shell ou alterações na máquina."""
import json
import re
import shlex
import sqlite3
import subprocess
import sys
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = "https://sqlite.org/foreignkeys.html#fk_enable"

def exigir(valor, esperado):
    if valor != esperado:
        raise AssertionError((valor, esperado))

def exercitar(nome):
    guia = (ROOT / nome).read_text(encoding="utf-8")
    links = re.findall(r"\[[^\]]+\]\(([^)]+)\)", guia)
    exigir(links, ["ref.md"])
    # Convenção explícita desta fixture, não um parser de instruções genérico.
    expectativas = re.findall(r"^O resultado esperado é `([^`\r\n]+)`\.", guia, re.MULTILINE)
    exigir(len(expectativas), 1)
    linhas = re.findall(r"```console\n([^\n]+)\n```", guia)
    exigir(len(linhas), 1)
    args = shlex.split(linhas[0])
    # Só a fixture conhecida pode ser executada; nada de shell ou instruções externas.
    exigir(args[:2], ["python", "leitura.py"])
    exigir(args[4:], ["<", "entrada.json"])
    entrada = (ROOT / args[5]).read_text(encoding="utf-8")
    resultado = subprocess.run([sys.executable, "-B", str(ROOT / "leitura.py"), *args[2:4]],
                               input=entrada, text=True, capture_output=True,
                               timeout=5, check=False)
    return {"referencia_abre": (ROOT / links[0]).is_file(), "retorno": resultado.returncode,
            "efeito_correto": resultado.returncode == 0 and resultado.stdout == expectativas[0] + "\n"}

def observar(ligar):
    with closing(sqlite3.connect(":memory:")) as con:
        # Pré-condição explícita, antes da transação: não presumir default do build.
        con.execute("PRAGMA foreign_keys=" + ("ON" if ligar else "OFF"))
        con.executescript("CREATE TABLE pai (id INTEGER PRIMARY KEY); "
                          "CREATE TABLE filho (pai_id INTEGER REFERENCES pai(id));")
        try:
            con.execute("INSERT INTO filho VALUES (7)")
        except sqlite3.IntegrityError:
            rejeitado = True
        else:
            rejeitado = False
        return {"fonte": SOURCE, "versao": sqlite3.sqlite_version,
                "escopo": "ligado" if ligar else "desligado", "rejeita_orfao": rejeitado}

def concluir(evidencias, versao, escopo):
    # Esta consulta opera fatos observados da fixture; não valida linguagem natural.
    respostas = {r["rejeita_orfao"] for r in evidencias
                 if r["versao"] == versao and r["escopo"] == escopo}
    if len(respostas) != 1:
        return "NAO_MEDIDO"
    return "sim" if respostas == {True} else "nao"

def main():
    antigo, atual = (exercitar(nome) for nome in ("guia-antigo.md", "guia-atual.md"))
    exigir(antigo, {"referencia_abre":True, "retorno":2, "efeito_correto":False})
    exigir(atual, {"referencia_abre":True, "retorno":0, "efeito_correto":True})
    evidencias = [observar(True), observar(False)]
    nova = sqlite3.sqlite_version
    exigir(evidencias[0]["fonte"], evidencias[1]["fonte"])
    exigir(evidencias[0]["versao"], evidencias[1]["versao"])
    # Reaproveitar a primeira resposta só porque a referência e a versão coincidem falha.
    exigir(evidencias[0]["rejeita_orfao"], True)
    exigir(evidencias[1]["rejeita_orfao"], False)
    casos = {"ligado":concluir(evidencias, nova, "ligado"),
             "desligado":concluir(evidencias, nova, "desligado"),
             "sem_escopo":concluir(evidencias, nova, None),
             "versao_nao_exercitada":concluir(evidencias, "nao-testada", "ligado"),
             "conflito_injetado":concluir(evidencias+[dict(evidencias[0],rejeita_orfao=False)],
                                          nova, "ligado")}
    exigir(casos, {"ligado":"sim", "desligado":"nao", "sem_escopo":"NAO_MEDIDO",
                   "versao_nao_exercitada":"NAO_MEDIDO", "conflito_injetado":"NAO_MEDIDO"})
    return {"resultado":"PASSOU", "python":sys.version.split()[0], "sqlite":nova,
            "guias":{"antigo":antigo, "atual":atual}, "fontes":evidencias, "perguntas":casos,
            "nao_medido":["leitura humana", "outras versoes", "inferencia semantica automatica"]}
if __name__ == "__main__":
    print(json.dumps(main(), ensure_ascii=False, sort_keys=True, indent=2))
