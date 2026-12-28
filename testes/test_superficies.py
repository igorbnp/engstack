"""Contraprovas de mapa/receitas; inventário não é prova do produto."""
from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from ferramentas.qualidade.superficies import codigo_saida, validar_superficies

RAIZ = Path(__file__).resolve().parent.parent
REV = "a" * 40
OUTRA = "b" * 40


def fixture() -> tuple[dict, dict]:
    clientes = ("cli", "biblioteca", "api", "gui", "teclado", "gamepad", "outro")
    entradas = [{"id":f"consulta-{c}","funcionalidade":"consulta","cliente":c,"destino":"Linux",
                 "fonte":f"fixture/{c}","entrada":f"ponto {c}"} for c in clientes]
    inventario = {"versao":1,"revisao":REV,"estado":"PASSOU",
                  "escopo":"fixture de sete entradas","motivo":None,"entradas":entradas}
    mapa = {"versao":1,"revisao":REV,"receita":{
        "preparo":"fixture","prontidao":"build e estado","isolamento":"temporario",
        "captura":"acoes e estado","limpeza":"so fixture; evidencia fica"
    }, "entradas":[{**e,"precondicao":"fixture limpa","acao":"exercitar entrada",
                      "observavel":"resultado verificavel","estado":"PASSOU",
                      "revisao_prova":REV,"evidencia":"referencia declarada","motivo":None}
                     for e in entradas]}
    mapa["entradas"][5].update(estado="NAO_MEDIDO", revisao_prova=None, evidencia=None,
                               motivo="Gamepad ausente; nao tentado fisicamente")
    mapa["entradas"][6].update(estado="NAO_MEDIDO", revisao_prova=None, evidencia=None,
                               motivo="Protocolo desconhecido; nao tentado")
    return inventario, mapa


class TestSuperficies(unittest.TestCase):
    def test_superficies_nao_cobrem_umas_as_outras(self):
        i, m = fixture()
        res = validar_superficies(i, m)
        self.assertEqual(res["estrutura"], "PASSOU")
        self.assertEqual(res["produto"], "NAO_MEDIDO")
        self.assertEqual(res["evidencia_executada"], "NAO_MEDIDO")
        self.assertEqual(res["declaracoes"]["NAO_MEDIDO"], ["consulta-gamepad","consulta-outro"])
        self.assertEqual(codigo_saida(res), 0)
        self.assertEqual(codigo_saida(res, entrega=True), 1)
        for rem in (0,1,2,3,4,5,6):
            with self.subTest(rem=rem):
                copia = copy.deepcopy(m)
                ident = copia["entradas"].pop(rem)["id"]
                res = validar_superficies(i, copia)
                self.assertEqual(res["faltantes"], [ident])
                self.assertEqual(codigo_saida(res), 1)
                self.assertIn(ident, res["declaracoes"]["NAO_MEDIDO"])

    def test_revisao_e_evidencia_obsoletas_nao_sao_bug_de_produto(self):
        i, m = fixture()
        i["revisao"] = OUTRA
        res = validar_superficies(i, m)
        self.assertEqual(res["frescura"], "STALE")
        self.assertEqual(res["produto"], "NAO_MEDIDO")
        self.assertEqual(len(res["declaracoes"]["NAO_MEDIDO"]), 7)
        self.assertEqual(codigo_saida(res), 1)
        # Renomear a revisão do mapa não requalifica recibos antigos.
        m["revisao"] = OUTRA
        res = validar_superficies(i, m)
        self.assertEqual(res["frescura"], "STALE")
        self.assertEqual(len(res["provas_obsoletas"]), 5)
        self.assertEqual(codigo_saida(res), 1)

    def test_declaracao_de_regressao_produto_e_inventario_incerto(self):
        i, m = fixture()
        m["entradas"][0].update(estado="FALHOU", evidencia="repro declarada")
        res = validar_superficies(i, m)
        self.assertEqual(res["frescura"], "PASSOU")
        self.assertEqual(res["declaracoes"]["FALHOU"], ["consulta-cli"])
        self.assertEqual(res["produto"], "NAO_MEDIDO")
        i["estado"] = "NAO_MEDIDO"; i["motivo"] = "outra classe ainda por descobrir"
        res = validar_superficies(i, m)
        self.assertEqual(res["inventario_declarado"], "NAO_MEDIDO")
        self.assertEqual(codigo_saida(res, entrega=True), 1)
        i["entradas"] = []; m["entradas"] = []
        res = validar_superficies(i, m)
        self.assertEqual(res["estrutura"], "PASSOU")
        self.assertEqual(codigo_saida(res, entrega=True), 1)
        i["estado"] = "PASSOU"
        self.assertEqual(codigo_saida(validar_superficies(i, m)), 1)

    def test_contraprovas_estruturais(self):
        mutacoes = [
            lambda i,m:m["entradas"][1].update(cliente="cli"),
            lambda i,m:m["entradas"][0].update(destino="Windows"),
            lambda i,m:m["entradas"][1].pop("observavel"),
            lambda i,m:m["entradas"][0].update(evidencia=None),
            lambda i,m:m["entradas"][0].update(revisao_prova=None),
            lambda i,m:m["entradas"][5].update(motivo=""),
            lambda i,m:i["entradas"].append(copy.deepcopy(i["entradas"][0])),
            lambda i,m:i["entradas"].append({**i["entradas"][0], "id":"duplicada"}),
            lambda i,m:m["entradas"].append({**m["entradas"][0], "id":"extra", "entrada":"outra"}),
            lambda i,m:m["receita"].pop("limpeza"),
            lambda i,m:i.update(versao=True),
            lambda i,m:m.update(revisao="nao-revisao"),
        ]
        for n, mutar in enumerate(mutacoes):
            with self.subTest(n=n):
                i,m=fixture(); mutar(i,m)
                res=validar_superficies(i,m)
                self.assertEqual(codigo_saida(res), 1, res)
                self.assertEqual(res["produto"],"NAO_MEDIDO")

    def test_nao_aceita_autocomparacao_ou_alias_antes_da_leitura(self):
        i,m=fixture()
        for linha in m["entradas"]:
            linha.update(estado="PASSOU",evidencia="declaracao",revisao_prova=REV)
        unido={**i, **m}
        self.assertEqual(codigo_saida(validar_superficies(unido, unido), entrega=True),1)
        with tempfile.TemporaryDirectory(prefix="Mapa alias ") as tmp:
            p=Path(tmp)/"unido.json"
            p.write_text(json.dumps(unido),encoding="utf-8")
            antes=p.read_bytes()
            aliases=[p,p.parent/"." / p.name]
            hard=p.parent/"hardlink.json"
            try:
                os.link(p,hard)
            except OSError:
                pass  # filesystem sem suporte; mesmo arquivo ainda testado
            else:
                aliases.append(hard)
            symlink=p.parent/"symlink.json"
            try:
                symlink.symlink_to(p)
            except OSError:
                pass  # Windows pode exigir permissao especifica
            else:
                aliases.append(symlink)
            for alias in aliases:
                with self.subTest(alias=alias.name):
                    base=[sys.executable,"-B","-m","ferramentas.qualidade.superficies",
                          str(p),str(alias),"--entrega"]
                    bad=subprocess.run(base,cwd=RAIZ,capture_output=True,text=True,timeout=10)
                    self.assertEqual(bad.returncode,1)
                    self.assertIn("arquivos distintos",bad.stdout)
                    self.assertEqual(p.read_bytes(),antes)
            # Mesmo arquivo invalido deve ser recusado por identidade, nao decode.
            p.write_bytes(b"nao JSON")
            bad=subprocess.run([sys.executable,"-B","-m","ferramentas.qualidade.superficies",
                                str(p),str(p)],cwd=RAIZ,capture_output=True,text=True,timeout=10)
            self.assertEqual(bad.returncode,1)
            self.assertIn("arquivos distintos",bad.stdout)

    def test_cli_real_e_sem_mutacao(self):
        i,m=fixture()
        for linha in m["entradas"]:
            linha.update(estado="PASSOU",evidencia="declaracao",revisao_prova=REV)
        with tempfile.TemporaryDirectory(prefix="Mapa sintético ") as tmp:
            p,q=Path(tmp)/"inventario.json",Path(tmp)/"mapa.json"
            p.write_text(json.dumps(i),encoding="utf-8")
            q.write_text(json.dumps(m),encoding="utf-8")
            base=[sys.executable,"-B","-m","ferramentas.qualidade.superficies",str(p),str(q),"--entrega"]
            antes=p.read_bytes(),q.read_bytes()
            ok=subprocess.run(base,cwd=RAIZ,capture_output=True,text=True,timeout=10)
            self.assertEqual(ok.returncode,0,ok.stderr)
            self.assertEqual(json.loads(ok.stdout)["evidencia_executada"],"NAO_MEDIDO")
            self.assertEqual((p.read_bytes(),q.read_bytes()),antes)
            m["entradas"].pop(1);q.write_text(json.dumps(m),encoding="utf-8")
            bad=subprocess.run(base,cwd=RAIZ,capture_output=True,text=True,timeout=10)
            self.assertEqual(bad.returncode,1)
            self.assertEqual(json.loads(bad.stdout)["faltantes"],["consulta-biblioteca"])


if __name__ == "__main__":
    unittest.main()
