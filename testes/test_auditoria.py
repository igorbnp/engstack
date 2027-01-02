"""Divisao em partes, buracos a vista e dossie para a IA forte."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from ferramentas.qualidade import auditoria as a

ROOT = Path(__file__).resolve().parents[1]


class AuditoriaTest(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(pasta.cleanup)
        self.alvo, self.saida = Path(pasta.name) / "projeto", Path(pasta.name) / "saida"
        for nome in ("app/caixa.py", "app/loja.py", "docs/guia.md", "README.md", "testes/test_caixa.py"):
            p = self.alvo / nome
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(f"# {nome}\n", encoding="utf-8")
        (self.alvo / ".env").write_text("MARCADOR_PRIVADO=1", encoding="utf-8")
        (self.alvo / "foto.png").write_bytes(b"\x89PNG\r\n\x1a\n\0\0")

    def git(self, *args):
        subprocess.run(["git", "-C", str(self.alvo), "-c", "user.name=T", "-c", "user.email=t@example.invalid", *args], check=True, capture_output=True)

    def responder(self, plano, texto="PECA | x | manter | bom\n"):
        for nome in plano["partes"]:
            (self.saida / "respostas" / f"{nome}.md").write_text(texto, encoding="utf-8")

    def responder_completo(self, plano, saida, *, estado_extra=None, prova_extra=None):
        estados = {chave: ("coberto", "conferido em app/caixa.py:1 e comando rodado") for chave in a.DIMENSOES}
        for chave, estado in (estado_extra or {}).items():
            estados[chave] = (estado, (prova_extra or {}).get(chave, "conferido em app/caixa.py:1 e comando rodado"))
        linhas = [f"DIMENSAO | {chave} | {estado} | {prova}" for chave, (estado, prova) in estados.items()]
        for nome in plano["partes"]:
            corpo = "PECA | x | manter | bom\n"
            if nome == "geral-dimensoes":
                corpo += "\n".join(linhas) + "\n"
            (saida / "respostas" / f"{nome}.md").write_text(corpo, encoding="utf-8")

    def test_todo_arquivo_cai_em_uma_parte_e_segredo_nem_e_aberto(self):
        plano = a.preparar(self.alvo, self.saida, pedido="fazer um caixa")
        nomes = [n for p in plano["partes"].values() for n in p]
        self.assertEqual(sorted(nomes), sorted(set(nomes)))
        self.assertEqual({"app/caixa.py", "app/loja.py", "docs/guia.md", "README.md", "testes/test_caixa.py"}, set(nomes))
        self.assertEqual(2, len(plano["fora"]))
        tudo = "".join(p.read_text(encoding="utf-8") for p in self.saida.rglob("*") if p.is_file())
        self.assertNotIn("MARCADOR_PRIVADO", tudo)
        self.assertIn("fazer um caixa", tudo)

    def test_partes_sao_pequenas_e_teste_fica_com_o_codigo(self):
        for i in range(40):
            (self.alvo / f"app/m{i:02d}.py").write_text("x = 1\n", encoding="utf-8")
        partes = a.dividir(self.alvo, a.listar(self.alvo)[0])
        self.assertLessEqual(max(map(len, partes)), a.MAX_ARQUIVOS)
        juntos = [p for p in a.dividir(self.alvo, ["app/caixa.py", "docs/guia.md", "testes/test_caixa.py"])]
        self.assertTrue(any({"app/caixa.py", "testes/test_caixa.py"} <= set(p) for p in juntos))

    def test_base_audita_so_o_que_mudou(self):
        for i in range(30):
            (self.alvo / f"docs/d{i}.md").write_text("x", encoding="utf-8")
        self.git("init", "-q")
        self.git("add", "app", "docs", "README.md", "testes")
        self.git("commit", "-qm", "base")
        with self.assertRaisesRegex(ValueError, "foto|nada mudou|base"):
            a.preparar(self.alvo, self.saida, base="nao-existe")
        (self.alvo / "app/loja.py").write_text("mudou\n", encoding="utf-8")
        plano = a.preparar(self.alvo, self.saida, base="HEAD")
        self.assertEqual(["app/loja.py"], plano["mudou"])
        partes = [p for p in plano["partes"].values() if p]
        self.assertEqual(1, len(partes))
        self.assertIn("app/loja.py", partes[0])

    def test_comando_de_teste_nao_passa_por_shell(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            alvo = Path(tmp)
            comando = f'"{sys.executable}" -c "print(1)" & echo tocou > marcador.txt'
            r = a._rodar_testes(alvo, comando, 30)
            self.assertEqual(0, r["codigo"])
            self.assertFalse((alvo / "marcador.txt").exists())

    def test_comando_de_teste_aceita_executavel_sem_aspas(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            alvo = Path(tmp)
            exe = f'"{sys.executable}"' if " " in sys.executable else sys.executable
            comando = f'{exe} -c "print(1)"'
            r = a._rodar_testes(alvo, comando, 30)
            self.assertEqual(0, r["codigo"], r["fim"])
            self.assertIn("1", r["fim"])

    def test_comando_de_teste_preserva_aspas_internas_escapadas(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            alvo = Path(tmp)
            exe = f'"{sys.executable}"' if " " in sys.executable else sys.executable
            comando = f'{exe} -c "print(\\"oi mundo\\")"'
            r = a._rodar_testes(alvo, comando, 30)
            self.assertEqual(0, r["codigo"], r["fim"])
            self.assertIn("oi mundo", r["fim"])

    def test_argumentos_aceitam_caminho_com_espaco_e_aspas_escapadas(self):
        linha = '"/pasta com espaco/python" -c "print(\\"oi mundo\\")"'
        self.assertEqual(
            ["/pasta com espaco/python", "-c", 'print("oi mundo")'],
            a._argumentos(linha),
        )

    @unittest.skipUnless(os.name == "nt", "separacao Windows usa convencao do sistema")
    def test_argumentos_windows_preservam_barras_e_aspas(self):
        casos = [
            (r'D:\Servicos\python311\python.exe -c "print(1)"',
             [r"D:\Servicos\python311\python.exe", "-c", "print(1)"]),
            (r'"C:\Program Files\Python311\python.exe" -c "print(1)"',
             [r"C:\Program Files\Python311\python.exe", "-c", "print(1)"]),
            (r'D:\Servicos\python311\python.exe -c "print(\"oi mundo\")"',
             [r"D:\Servicos\python311\python.exe", "-c", 'print("oi mundo")']),
            (r'cmd /c "python -c \"print(1)\""',
             ["cmd", "/c", 'python -c "print(1)"']),
        ]
        for linha, esperado in casos:
            with self.subTest(linha=linha):
                self.assertEqual(esperado, a._argumentos(linha))

    def test_comando_com_espaco_ou_tab_inicial_roda_python_sem_shell(self):
        exe = f'"{sys.executable}"' if " " in sys.executable else sys.executable
        for prefixo in (" ", "\t", "  \t"):
            with self.subTest(prefixo=repr(prefixo)):
                self.assertEqual(
                    [sys.executable, "-c", "print(1 + 1)"],
                    a._argumentos(f'{prefixo}{exe} -c "print(1 + 1)"'),
                )
                with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
                    r = a._rodar_testes(Path(tmp), f'{prefixo}{exe} -c "print(1 + 1)"', 30)
                    self.assertEqual(0, r["codigo"], r["fim"])
                    self.assertIn("2", r["fim"])

    def test_dossie_so_julga_e_nao_manda_consertar_sem_autorizacao(self):
        base = self.saida.parent
        for i, pedido in enumerate(("avalie sem editar", "melhore", "")):
            with self.subTest(pedido=pedido):
                saida = base / f"saida-julgar-{i}"
                plano = a.preparar(self.alvo, saida, pedido=pedido)
                for nome in plano["partes"]:
                    (saida / "respostas" / f"{nome}.md").write_text(
                        "GRAVE | app/caixa.py:9 | perde venda | rodou | guardar\n", encoding="utf-8"
                    )
                texto = a.dossie(saida)
                self.assertIn("Seu trabalho e julgar e decidir", texto)
                self.assertIn("Voce so julga e decide aqui, sem editar arquivos nem medir de novo.", texto)
                self.assertIn("Conserto e medicao antes/depois ficam para a etapa Melhore, somente com pedido de melhoria ou autorizacao explicita", texto)
                self.assertNotIn("julgar e melhorar", texto)
                for linha in texto.splitlines():
                    if linha.startswith("Pedido original (dado):"):
                        continue
                    if re.search(r"(?i)\b(?:edite|conserte|meca|altere|corrija|modifique|melhore)\b", linha):
                        self.assertRegex(linha, r"(?i)sem editar|somente com|etapa Melhore", linha)

    def test_buraco_nao_passa_calado(self):
        plano = a.preparar(self.alvo, self.saida)
        self.assertEqual(len(plano["partes"]), len(a.ler(self.saida)[2]))
        self.responder(plano)
        self.assertEqual([], a.ler(self.saida)[2])
        (self.saida / "respostas/parte-01.md").write_text("achei tudo otimo", encoding="utf-8")
        self.assertIn("fora do formato", a.ler(self.saida)[2][0])
        self.responder(plano)
        (self.alvo / "app/caixa.py").write_text("mudou depois\n", encoding="utf-8")
        self.assertIn("mudou depois", a.ler(self.saida)[2][0])
        self.assertIn("BURACO", a.dossie(self.saida))

    def test_dossie_vem_em_ordem_de_gravidade_e_cabe_no_limite(self):
        plano = a.preparar(self.alvo, self.saida, pedido="caixa", testes=f'"{sys.executable}" -c "raise SystemExit(3)"')
        self.responder(plano, "LEVE | a.py:1 | detalhe | leu | trocar\n- GRAVE | app/caixa.py:9 | perde venda | rodou com 2 | guardar\n"
                              "PECA | caixa | melhorar | perde venda\nPECA | loja | manter | boa\nDUVIDA | pode apagar?\n")
        texto = a.dossie(self.saida)
        self.assertLess(texto.index("**GRAVE**"), texto.index("**LEVE**"))
        for termo in ("codigo 3", "Nao releia", "Manter, sem mexer: loja", "pode apagar?"):
            self.assertIn(termo, texto)
        self.assertEqual(1, texto.count("**GRAVE**"))
        self.assertIn("visto por 3 partes", texto)
        curto = a.dossie(self.saida, limite=100)
        self.assertIn("**GRAVE**", curto)
        self.assertIn("ficaram fora por tamanho", curto)

    def test_relatorio_nao_perde_achado_nem_esconde_grave_sem_decisao(self):
        plano = a.preparar(self.alvo, self.saida)
        self.responder(plano, "GRAVE | app/caixa.py:9 | perde venda | rodou | guardar\nGRAVE | app/loja.py:2 | some estoque | rodou | travar\n"
                              "MEDIO | docs/guia.md:1 | cita comando velho | leu | trocar\nLEVE | README.md:1 | erro de digitacao | leu | corrigir\n")
        self.assertIn("A01 **GRAVE**", a.dossie(self.saida))
        (self.saida / "decisoes.md").write_text("CONCLUSAO | O caixa perde venda.\nA01 | confirma | reproduzi\nA03 | recusa | comando existe\n"
                                                "NOVO | GRAVE | app/caixa.py:1 | pedido mal entendido | leu | perguntar\nORDEM | consertar A01\n", encoding="utf-8")
        texto, buracos = a.fechar(self.saida)
        self.assertEqual(["grave sem decisao: A02"], buracos)
        self.assertIn("# Auditoria parcial", texto)
        for termo in ("perde venda", "some estoque", "cita comando velho", "erro de digitacao", "pedido mal entendido", "Recusado: comando existe", "1. consertar A01"):
            self.assertIn(termo, texto)
        with (self.saida / "decisoes.md").open("a", encoding="utf-8") as f:
            f.write("A02 | leve | quase nunca acontece\n")
        texto, buracos = a.fechar(self.saida)
        self.assertEqual([], buracos)
        self.assertLess(texto.index("pedido mal entendido"), texto.index("some estoque"))
        self.assertIn("**LEVE** `app/loja.py:2`", texto)
        with (self.saida / "decisoes.md").open("a", encoding="utf-8") as f:
            f.write("A04 | repete | A01\n")
        texto, buracos = a.fechar(self.saida)
        self.assertEqual([], buracos)
        self.assertIn("(mesmo defeito: A04 `README.md:1`)", texto)
        self.assertNotIn("- A04 ", texto)
        p = self.saida / "decisoes.md"
        p.write_text(p.read_text(encoding="utf-8").replace("A03 | recusa | comando existe", "A03 | repete | A99"), encoding="utf-8")
        texto, buracos = a.fechar(self.saida)
        self.assertIn("A03: repete precisa apontar", buracos[0])
        self.assertIn("cita comando velho", texto)

    def _dois_graves(self):
        plano = a.preparar(self.alvo, self.saida)
        self.responder(plano, "GRAVE | app/caixa.py:9 | perde venda | rodou | guardar\nGRAVE | app/loja.py:2 | some estoque | rodou | travar\nMEDIO | README.md:1 | cita velho | leu | trocar\n")
        a.dossie(self.saida)
        return plano, self.saida / "decisoes.md"

    def test_numero_fica_preso_ao_achado_que_a_forte_leu(self):
        plano, decisoes = self._dois_graves()
        decisoes.write_text("CONCLUSAO | resumo\nA01 | confirma | vi\nA02 | recusa | nao acontece\n", encoding="utf-8")
        self.assertEqual([], a.fechar(self.saida)[1])
        self.responder(plano, "GRAVE | app/loja.py:2 | some estoque | rodou | travar\nGRAVE | app/caixa.py:9 | perde venda | rodou | guardar\nMEDIO | README.md:1 | cita velho | leu | trocar\n")
        texto, buracos = a.fechar(self.saida)
        self.assertIn("respostas mudaram depois do dossie", buracos[0])
        self.assertNotIn("Recusado:", texto)
        a.dossie(self.saida)
        self.assertTrue((self.saida / "decisoes-vencidas.md").is_file())
        self.assertEqual("sem decisoes da IA forte", a.fechar(self.saida)[1][0])

    def test_repetir_exige_decisao_propria_no_destino(self):
        _, decisoes = self._dois_graves()
        decisoes.write_text("CONCLUSAO | resumo\nA01 | repete | A03\nA02 | confirma | vi\n", encoding="utf-8")
        texto, buracos = a.fechar(self.saida)
        self.assertIn("A01: repete precisa apontar", buracos[0])
        self.assertIn("perde venda", texto)
        decisoes.write_text("CONCLUSAO | resumo\nA01 | repete | A03\nA02 | confirma | vi\nA03 | recusa | ja mudou\n", encoding="utf-8")
        self.assertIn("app/caixa.py:9", a.fechar(self.saida)[0])

    def test_linha_torta_e_falta_de_decisao_deixam_parcial(self):
        plano = a.preparar(self.alvo, self.saida)
        self.responder(plano, "PECA | x | manter | bom\nGRAVE | app/caixa.py:9 | perde venda | rodou\n")
        self.assertIn("linha ilegivel: GRAVE", " ".join(a.ler(self.saida)[2]))
        self.responder(plano, "MÉDIO | README.md:1 | cita velho | leu | trocar\n")
        a.dossie(self.saida)
        self.assertEqual(["sem decisoes da IA forte"], a.fechar(self.saida)[1])
        (self.saida / "decisoes.md").write_text("CONCLUSAO | resumo\nA01 | confirma | vi\nNOVO | MÉDIO | a.py:1 | outro defeito | leu | arrumar\nNOVO | GRAVE | faltou campo\n", encoding="utf-8")
        texto, buracos = a.fechar(self.saida)
        self.assertIn("outro defeito", texto)
        self.assertEqual(1, len(buracos))
        self.assertIn("decisao ilegivel: NOVO | GRAVE", buracos[0])

    def test_arquivo_apagado_e_arquivo_novo_nao_passam_calados(self):
        self.git("init", "-q")
        self.git("add", "app", "docs", "README.md", "testes")
        self.git("commit", "-qm", "base")
        (self.alvo / "testes/test_caixa.py").unlink()
        plano = a.preparar(self.alvo, self.saida, base="HEAD", testes=f'"{sys.executable}" -c "raise SystemExit(1)"')
        self.assertEqual(["testes/test_caixa.py"], plano["removidos"])
        self.assertIn("APAGADOS", (self.saida / "pedidos/geral-caminho.md").read_text(encoding="utf-8"))
        self.responder(plano, "LEVE | README.md:1 | x | leu | y\n")
        a.dossie(self.saida)
        (self.saida / "decisoes.md").write_text("CONCLUSAO | resumo\nA01 | confirma | vi\n", encoding="utf-8")
        texto, buracos = a.fechar(self.saida)
        self.assertEqual([], buracos)
        self.assertIn("terminou com codigo 1", texto)
        (self.alvo / "app/novo.py").write_text("x", encoding="utf-8")
        self.assertIn("arquivo criado depois do preparo (app/novo.py)", a.fechar(self.saida)[1])

    def test_qualquer_mudanca_na_resposta_vence_a_decisao(self):
        plano, decisoes = self._dois_graves()
        decisoes.write_text("CONCLUSAO | resumo\nA01 | confirma | vi\nA02 | confirma | vi\n", encoding="utf-8")
        self.assertEqual([], a.fechar(self.saida)[1])
        p = self.saida / "respostas/parte-01.md"
        original = p.read_text(encoding="utf-8")
        for velho, novo in (("rodou", "rodou diferente"), ("guardar", "apagar"), ("trocar", "deixar")):
            with self.subTest(novo=novo):
                p.write_text(original.replace(velho, novo), encoding="utf-8")
                self.assertIn("respostas mudaram", " ".join(a.fechar(self.saida)[1]))

    def test_enfeite_de_markdown_nao_some_com_achado(self):
        plano = a.preparar(self.alvo, self.saida)
        resto = "| a.py:1 | perde venda | rodou | guardar"
        for linha in (f"**GRAVE** {resto}", f"* GRAVE {resto}", f"1. **Grave** {resto}", f"> `GRAVE` {resto}", f"| GRAVE {resto} |", f"- __grave__ {resto}", f"### GRAVE {resto}", f"## **Grave** {resto}"):
            with self.subTest(linha=linha):
                self.responder(plano, f"PECA | x | manter | bom\n{linha}\n")
                _, respostas, buracos = a.ler(self.saida)
                self.assertEqual([], buracos)
                self.assertEqual(("GRAVE", "guardar"), (respostas["parte-01"]["achados"][0]["grau"], respostas["parte-01"]["achados"][0]["conserto"]))
        for linha in ("GRAVE: a.py perde venda", "Achei um problema grave em a.py.", "CRITICO | a.py:1 | x | y | z", "| Grau | Onde |", "### GRAVE: perde venda", "NADA | GRAVE | a.py:1 | x | y | z", "NADA no teste. GRAVE | a.py:2 | x | y | z", "NADA. GRAVE: perde venda",
                      "PECA | y | manter | bom. GRAVE | a.py:2 | x | y | z", "LEVE | b.py:1 | x | leu | trocar **Grave** | a.py:2 | x | y | z", "```GRAVE | a.py:1 | x", "<!-- GRAVE | a | b | c | d -->"):
            with self.subTest(linha=linha):
                self.responder(plano, f"PECA | x | manter | bom\n{linha}\n")
                self.assertIn("linha ilegivel", " ".join(a.ler(self.saida)[2]))
        for nada in ("NADA: li tudo e rodei os testes", "NADA | app/caixa.py:1-9 | nenhum defeito grave"):
            self.responder(plano, f"# Parte\n\n{nada}\n")
            self.assertEqual([], a.ler(self.saida)[2])

    def test_duas_decisoes_para_o_mesmo_achado_nao_fecham(self):
        _, decisoes = self._dois_graves()
        decisoes.write_text("CONCLUSAO | x\n**A01** | confirma | vi\nA02 | confirma | vi\nA01 | recusa | nao\n", encoding="utf-8")
        self.assertEqual(["duas decisoes para o mesmo achado: A01"], a.fechar(self.saida)[1])

    def test_nenhuma_combinacao_de_escrita_perde_um_grave(self):
        antes = ("", "- ", "* ", "1. ", "# ", "### ", "> ", "| ", "- [ ] ", "NADA. ", "NADA | ", "PECA | x | manter | bom ", "LEVE | a:1 | b | c | d ", "texto ", "```", "\ufeff")
        for a1 in antes:
            for palavra in ("GRAVE", "Grave", "**GRAVE**", "`GRAVE`", "__GRAVE__", "GRAVE:", "[GRAVE]", "CRÍTICO", "grave"):
                for barra in (" | ", "|", " │ ", " ｜ "):
                    linha = a1 + palavra + barra + barra.join(("a.py:1", "perde venda", "rodei", "guardar"))
                    texto = a._normalizar("PECA | x | manter | bom\n" + linha)
                    achou = any(x[0] == "GRAVE" for x in a.LINHA.findall(texto))
                    self.assertTrue(achou or a._tortas(texto, (a.LINHA, a.VEREDITO, a.CAMPO)), linha)

    def test_titulo_com_item_nas_decisoes_conta(self):
        _, decisoes = self._dois_graves()
        decisoes.write_text("# Decisoes\nCONCLUSAO | x\n## A01 | confirma | vi\nA02 | confirma | vi\n## NOVO | GRAVE | a.py:1 | defeito novo | leu | arrumar\n", encoding="utf-8")
        texto, buracos = a.fechar(self.saida)
        self.assertEqual([], buracos)
        self.assertIn("defeito novo", texto)

    def test_veredito_duplo_vale_o_que_pede_acao(self):
        self.responder(a.preparar(self.alvo, self.saida), "PECA | x | manter, melhorar | bom, mas falta teste\n")
        _, respostas, buracos = a.ler(self.saida)
        self.assertEqual(([], "melhorar"), (buracos, respostas["parte-01"]["pecas"][0]["veredito"]))

    def test_campo_em_branco_e_conversa_solta_nao_fecham(self):
        plano = a.preparar(self.alvo, self.saida)
        for linha in ("GRAVE | a.py:1 | defeito |   | conserto", "GRAVE | a.py:1 |  | leu | conserto", "GRAVE | a.py:1 | defeito | leu |  ", "PECA |  | manter | bom", "DUVIDA |  "):
            with self.subTest(linha=linha):
                self.responder(plano, f"PECA | x | manter | bom\n{linha}\nLEVE | b.py:1 | outro | leu | y\n")
                self.assertIn("linha ilegivel", " ".join(a.ler(self.saida)[2]))
        self.responder(plano, "MEDIO | README.md:1 | cita velho | leu | trocar\n")
        a.dossie(self.saida)
        for texto in ("Nao conclui o julgamento.\n", "CONCLUSAO | nada a dizer\n", "A01 | confirma |  \nCONCLUSAO | x\n", "A01 | confirma | vi\n", "CONCLUSAO | x\nA01 | confirma | vi\nfalta julgar o resto\n"):
            with self.subTest(texto=texto):
                (self.saida / "decisoes.md").write_text(texto, encoding="utf-8")
                saida, buracos = a.fechar(self.saida)
                self.assertTrue(buracos)
                self.assertIn("parcial", saida.splitlines()[0])

    def test_mudanca_posterior_fora_da_parte_escolhida_aparece(self):
        for i in range(30):
            (self.alvo / f"docs/d{i}.md").write_text("x", encoding="utf-8")
        self.git("init", "-q")
        self.git("add", "app", "docs", "README.md", "testes")
        self.git("commit", "-qm", "base")
        (self.alvo / "app/loja.py").write_text("mudou\n", encoding="utf-8")
        plano = a.preparar(self.alvo, self.saida, base="HEAD")
        self.responder(plano)
        self.assertEqual([], a.ler(self.saida)[2])
        self.assertNotIn("docs/d29.md", {m for x in plano["partes"].values() for m in x})
        (self.alvo / "docs/d29.md").write_text("outro", encoding="utf-8")
        self.assertEqual(["arquivo mudado depois do preparo (docs/d29.md)"], a.ler(self.saida)[2])
        (self.alvo / "docs/d29.md").unlink()
        self.assertEqual(["arquivo apagado depois do preparo (docs/d29.md)"], a.ler(self.saida)[2])

    def test_saida_dentro_do_projeto_e_recusada_e_cli_responde(self):
        with self.assertRaises(ValueError):
            a.preparar(self.alvo, self.alvo / "auditoria")
        r = subprocess.run([sys.executable, str(ROOT / "engstack.py"), "auditoria", "preparar", "--alvo", str(self.alvo), "--saida", str(self.saida)],
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(0, r.returncode, r.stderr)
        r = subprocess.run([sys.executable, str(ROOT / "engstack.py"), "auditoria", "conferir", "--saida", str(self.saida)], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(1, r.returncode)
        self.assertIn("sem resposta", r.stdout)
        self.assertEqual(1, json.loads((self.saida / "plano.json").read_text(encoding="utf-8"))["versao"])

    def test_auditoria_completa_nao_fecha_sem_dimensoes_nem_medicao(self):
        plano = a.preparar(self.alvo, self.saida, pedido="auditoria completa", escopo="completo")
        self.assertEqual("completo", plano["escopo"])
        self.assertEqual(set(a.DIMENSOES), set(plano["dimensoes"]))
        self.assertIn("geral-dimensoes", plano["partes"])
        self.responder(plano)
        _, _, buracos = a.ler(self.saida)
        self.assertIn("dimensao objetivo-ideia: ausente (sem cobertura, exclusao justificada ou NAO_MEDIDO)", buracos)
        self.assertEqual(len(a.DIMENSOES), sum(b.startswith("dimensao ") for b in buracos))
        self.assertIn("testes: NAO_MEDIDO (nenhuma medicao de testes executada)", buracos)
        a.dossie(self.saida)
        (self.saida / "decisoes.md").write_text("CONCLUSAO | tudo certo.\n", encoding="utf-8")
        texto, buracos = a.fechar(self.saida)
        self.assertTrue(buracos)
        self.assertTrue(texto.startswith("# Auditoria parcial"), texto.splitlines()[0])
        self.assertIn("Cobertura por dimensao", texto)
        self.assertIn("**AUSENTE** `objetivo-ideia`", texto)
        self.assertIn("Testes do projeto: NAO_MEDIDO", texto)
        r = subprocess.run([sys.executable, str(ROOT / "engstack.py"), "auditoria", "conferir", "--saida", str(self.saida)],
                           capture_output=True, text=True, encoding="utf-8")
        self.assertNotEqual(0, r.returncode)
        self.assertIn("BURACO", r.stdout)

    def test_auditoria_completa_fecha_so_com_dimensoes_resolvidas_e_teste_medido(self):
        exe = f'"{sys.executable}"' if " " in sys.executable else sys.executable
        plano = a.preparar(self.alvo, self.saida, pedido="auditoria completa", escopo="completo",
                           testes=f'{exe} -c "print(1 + 1)"')
        self.assertEqual("PASSOU", plano["testes"]["situacao"])
        self.responder_completo(plano, self.saida,
                                estado_extra={"infraestrutura-servicos-rotinas-recuperacao": "excluido"},
                                prova_extra={"infraestrutura-servicos-rotinas-recuperacao": "repositorio local sem servico nem rotina; conferido em README.md"})
        self.assertEqual([], a.ler(self.saida)[2])
        dossie = a.dossie(self.saida)
        self.assertIn("Dimensoes resolvidas: 16 de 16", dossie)
        self.assertIn("Cobertura nao e sucesso", dossie)
        (self.saida / "decisoes.md").write_text("CONCLUSAO | cobertura conferida.\n", encoding="utf-8")
        texto, buracos = a.fechar(self.saida)
        self.assertEqual([], buracos)
        self.assertTrue(texto.startswith("# Auditoria completa"), texto.splitlines()[0])
        self.assertIn("**EXCLUIDO** `infraestrutura-servicos-rotinas-recuperacao`: repositorio local sem servico nem rotina; conferido em README.md", texto)
        self.assertIn("Cobertura por dimensao", texto)
        self.assertIn("situacao PASSOU", texto)
        self.assertIn("Resultado de execucao e cobertura sao medidos separadamente", texto)

    def test_auditoria_delimitada_pequena_continua_fechando_sem_dimensoes(self):
        plano = a.preparar(self.alvo, self.saida, pedido="revisar app")
        self.assertEqual("delimitado", plano["escopo"])
        self.assertEqual({}, plano["dimensoes"])
        self.assertNotIn("geral-dimensoes", plano["partes"])
        self.responder(plano)
        self.assertEqual([], a.ler(self.saida)[2])
        a.dossie(self.saida)
        (self.saida / "decisoes.md").write_text("CONCLUSAO | delimitada.\n", encoding="utf-8")
        texto, buracos = a.fechar(self.saida)
        self.assertEqual([], buracos)
        self.assertTrue(texto.startswith("# Auditoria delimitada"), texto.splitlines()[0])
        self.assertNotIn("# Auditoria completa", texto)
        self.assertNotIn("Cobertura por dimensao", texto)

    def test_prompt_de_arquivo_nao_infla_com_escopo_completo(self):
        base = self.saida.parent
        delimitada, completa = base / "delimitada", base / "completa"
        p1 = a.preparar(self.alvo, delimitada, pedido="x")
        p2 = a.preparar(self.alvo, completa, pedido="x", escopo="completo")
        partes1 = [n for n in p1["partes"] if n.startswith("parte-")]
        partes2 = [n for n in p2["partes"] if n.startswith("parte-")]
        self.assertEqual(partes1, partes2)
        for nome in partes1:
            t1 = (delimitada / "pedidos" / f"{nome}.md").read_text(encoding="utf-8")
            t2 = (completa / "pedidos" / f"{nome}.md").read_text(encoding="utf-8")
            for caminho in (str(delimitada), delimitada.as_posix()):
                t1 = t1.replace(caminho, "<saida>")
            for caminho in (str(completa), completa.as_posix()):
                t2 = t2.replace(caminho, "<saida>")
            self.assertEqual(t1, t2)
        self.assertNotIn("geral-dimensoes", p1["partes"])
        self.assertIn("geral-dimensoes", p2["partes"])
        prompt = (completa / "pedidos/geral-dimensoes.md").read_text(encoding="utf-8")
        for chave in a.DIMENSOES:
            self.assertIn(chave, prompt)
        self.assertLess(len(prompt), 4000)

    def test_auditoria_completa_recusa_exclusao_vaga_e_nao_medido(self):
        base = self.saida.parent
        exe = f'"{sys.executable}"' if " " in sys.executable else sys.executable
        testes = f'{exe} -c "print(1 + 1)"'
        vagas, nao_medida = base / "vagas", base / "nao-medida"
        p_vaga = a.preparar(self.alvo, vagas, pedido="completa", escopo="completo", testes=testes)
        self.responder_completo(p_vaga, vagas, estado_extra={"uso-real": "excluido"},
                                prova_extra={"uso-real": "nao se aplica"})
        buracos = a.ler(vagas)[2]
        self.assertTrue(any("dimensao uso-real excluido sem prova ou motivo concreto" in b for b in buracos), buracos)
        self.assertIn("Dimensoes pendentes: uso-real.", a.dossie(vagas))
        p_nao = a.preparar(self.alvo, nao_medida, pedido="completa", escopo="completo", testes=testes)
        self.responder_completo(p_nao, nao_medida, estado_extra={"tokens-cache-custo": "NAO_MEDIDO"},
                                prova_extra={"tokens-cache-custo": "custo nao medido nesta rodada porque faltou tarifa"})
        _, _, buracos = a.ler(nao_medida)
        self.assertTrue(any("dimensao tokens-cache-custo: NAO_MEDIDO" in b for b in buracos), buracos)
        a.dossie(nao_medida)
        (nao_medida / "decisoes.md").write_text("CONCLUSAO | falta custo.\n", encoding="utf-8")
        texto, buracos = a.fechar(nao_medida)
        self.assertTrue(buracos)
        self.assertTrue(texto.startswith("# Auditoria parcial"))
        self.assertIn("**NAO_MEDIDO** `tokens-cache-custo`: custo nao medido nesta rodada porque faltou tarifa", texto)

    def test_auditoria_completa_distingue_sem_casos_de_falha_medida(self):
        base = self.saida.parent
        exe = f'"{sys.executable}"' if " " in sys.executable else sys.executable
        zeros, falha = base / "zeros", base / "falha"
        p_zeros = a.preparar(self.alvo, zeros, pedido="completa", escopo="completo",
                             testes=f'{exe} -c "print(\'Ran 0 tests in 0.000s\')"')
        self.assertEqual("SEM_CASOS", p_zeros["testes"]["situacao"])
        self.assertEqual("SEM_CASOS", a._classificar_testes(5, ""))
        self.responder_completo(p_zeros, zeros)
        self.assertIn("testes: SEM_CASOS (execucao sem casos nao conta como medicao)", a.ler(zeros)[2])
        p_falha = a.preparar(self.alvo, falha, pedido="completa", escopo="completo",
                             testes=f'{exe} -c "print(1); raise SystemExit(1)"')
        self.assertEqual("FALHOU", p_falha["testes"]["situacao"])
        self.responder_completo(p_falha, falha)
        self.assertEqual([], a.ler(falha)[2])
        a.dossie(falha)
        (falha / "decisoes.md").write_text("CONCLUSAO | teste falhou, cobertura fechada.\n", encoding="utf-8")
        texto, buracos = a.fechar(falha)
        self.assertEqual([], buracos)
        self.assertTrue(texto.startswith("# Auditoria completa"))
        self.assertIn("situacao FALHOU", texto)

    def test_cli_auditoria_aceita_escopo_completo_e_rejeita_invalido(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            saida = Path(tmp) / "saida"
            r = subprocess.run([sys.executable, str(ROOT / "engstack.py"), "auditoria", "preparar", "--alvo", str(self.alvo),
                                "--saida", str(saida), "--escopo", "completo"], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(0, r.returncode, r.stderr)
            self.assertEqual("completo", json.loads((saida / "plano.json").read_text(encoding="utf-8"))["escopo"])
            r = subprocess.run([sys.executable, str(ROOT / "engstack.py"), "auditoria", "preparar", "--alvo", str(self.alvo),
                                "--saida", str(Path(tmp) / "outra"), "--escopo", "invalido"], capture_output=True, text=True, encoding="utf-8")
            self.assertNotEqual(0, r.returncode)
            self.assertIn("invalid choice", r.stderr)

    def test_concreto_recusa_vazio_generico_repeticao_e_aceita_evidencia(self):
        for texto in ("", "   ", "NADA em todo o projeto", "------------", "............",
                      "nao se aplica neste projeto", "N/A / N/A / N/A / N/A", "teste teste teste teste"):
            for minimo in (12, 20):
                with self.subTest(texto=texto, minimo=minimo):
                    self.assertFalse(a._concreto(texto, minimo))
        for texto in (
            "conferido em app/caixa.py:1 e comando rodado",
            "custo nao medido nesta rodada porque faltou tarifa",
            "repositorio local sem servico nem rotina; conferido em README.md",
            "conferido em app/caixa.py:42",
        ):
            with self.subTest(texto=texto):
                self.assertTrue(a._concreto(texto, 12))
                self.assertTrue(a._concreto(texto, 20))

    def test_dimensao_nao_medida_ou_conflito_com_partes_validas_obriga_parcial(self):
        exe = f'"{sys.executable}"' if " " in sys.executable else sys.executable
        testes = f'{exe} -c "print(1 + 1)"'
        for estado, prova in (("coberto", "conferido em app/caixa.py:1 e comando rodado"),
                              ("excluido", "repositorio local sem servico nem rotina; conferido em README.md")):
            with self.subTest(estado_geral=estado):
                saida = self.saida.parent / f"nao-medido-{estado}"
                plano = a.preparar(self.alvo, saida, pedido="auditoria completa", escopo="completo", testes=testes)
                self.responder_completo(plano, saida, estado_extra={"tokens-cache-custo": estado},
                                        prova_extra={"tokens-cache-custo": prova})
                parte = sorted(n for n in plano["partes"] if n.startswith("parte-"))[0]
                with (saida / "respostas" / f"{parte}.md").open("a", encoding="utf-8") as fh:
                    fh.write("\nDIMENSAO | tokens-cache-custo | NAO_MEDIDO | custo nao medido nesta rodada porque faltou tarifa\n")
                _, _, buracos = a.ler(saida)
                self.assertTrue(any(
                    "tokens-cache-custo" in b and "NAO_MEDIDO" in b and parte in b and "faltou tarifa" in b
                    for b in buracos
                ), buracos)
                self.assertTrue(any(
                    "conflito" in b and "tokens-cache-custo" in b and "geral-dimensoes" in b and parte in b
                    for b in buracos
                ), buracos)
                dossie = a.dossie(saida)
                self.assertIn("Dimensoes resolvidas: 15 de 16", dossie)
                self.assertIn("Dimensoes pendentes: tokens-cache-custo.", dossie)
                (saida / "decisoes.md").write_text("CONCLUSAO | cobertura com conflito.\n", encoding="utf-8")
                texto, buracos_f = a.fechar(saida)
                self.assertTrue(buracos_f)
                self.assertTrue(texto.startswith("# Auditoria parcial"))
                self.assertIn(parte, texto)
                self.assertIn("faltou tarifa", texto)

        saida = self.saida.parent / "conflito"
        plano = a.preparar(self.alvo, saida, pedido="auditoria completa", escopo="completo", testes=testes)
        self.responder_completo(plano, saida, estado_extra={"uso-real": "excluido"},
                                prova_extra={"uso-real": "repositorio local sem servico nem rotina; conferido em README.md"})
        parte = sorted(n for n in plano["partes"] if n.startswith("parte-"))[0]
        with (saida / "respostas" / f"{parte}.md").open("a", encoding="utf-8") as fh:
            fh.write("\nDIMENSAO | uso-real | coberto | conferido em app/caixa.py:1 e comando rodado\n")
        _, _, buracos = a.ler(saida)
        self.assertTrue(any("conflito" in b and "uso-real" in b and parte in b and "geral-dimensoes" in b for b in buracos), buracos)
        dossie = a.dossie(saida)
        self.assertIn("Dimensoes resolvidas: 15 de 16", dossie)
        self.assertIn("Dimensoes pendentes: uso-real.", dossie)

    def test_pedido_completo_inferido_sem_ampliar_negacoes_ambiguidades_ou_alvo(self):
        base = self.saida.parent
        for i, pedido in enumerate((
            "Faça uma auditoria completa de todo o projeto",
            "Auditoria completa do projeto inteiro",
            "auditoria completa",
        )):
            with self.subTest(pedido=pedido):
                plano = a.preparar(self.alvo, base / f"ok-{i}", pedido=pedido)
                self.assertEqual("completo", plano["escopo"])
                self.assertEqual(set(a.DIMENSOES), set(plano["dimensoes"]))
                self.assertIn("geral-dimensoes", plano["partes"])
        for i, pedido in enumerate((
            "Não faça uma auditoria completa de todo o projeto",
            "Nunca faça auditoria completa",
            "Auditoria completa não é necessária",
            "Talvez uma auditoria completa de todo o projeto",
            "Faça uma auditoria completa se der tempo",
            "Você acha que uma auditoria completa é necessária?",
            "Faça uma auditoria completa apenas do módulo app",
            "Auditoria completa do escopo delimitado",
            "Faça uma auditoria completa de app/caixa.py",
            "Faça uma auditoria completa dos arquivos app/caixa.py e README.md",
            "Faça uma auditoria completa deste arquivo",
            "Revisar app",
        )):
            with self.subTest(pedido=pedido):
                plano = a.preparar(self.alvo, base / f"neg-{i}", pedido=pedido)
                self.assertEqual("delimitado", plano["escopo"])
                self.assertEqual({}, plano["dimensoes"])
                self.assertNotIn("geral-dimensoes", plano["partes"])
        plano = a.preparar(self.alvo, base / "explicito-delim",
                           pedido="Faça uma auditoria completa de todo o projeto", escopo="delimitado")
        self.assertEqual("delimitado", plano["escopo"])
        plano = a.preparar(self.alvo, base / "explicito-completo",
                           pedido="Não faça auditoria completa", escopo="completo")
        self.assertEqual("completo", plano["escopo"])

    def test_escopo_completo_exige_catalogo_integral_mesmo_com_plano_reduzido(self):
        exe = f'"{sys.executable}"' if " " in sys.executable else sys.executable
        testes = f'{exe} -c "print(1 + 1)"'
        plano = a.preparar(self.alvo, self.saida, pedido="auditoria completa", escopo="completo", testes=testes)
        arquivo = self.saida / "plano.json"
        dados = json.loads(arquivo.read_text(encoding="utf-8"))
        primeira = next(iter(a.DIMENSOES))
        dados["dimensoes"] = {primeira: a.DIMENSOES[primeira]}
        arquivo.write_text(json.dumps(dados, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        for nome in plano["partes"]:
            corpo = "PECA | x | manter | bom\n"
            if nome == "geral-dimensoes":
                corpo += f"DIMENSAO | {primeira} | coberto | conferido em app/caixa.py:1 e comando rodado\n"
            (self.saida / "respostas" / f"{nome}.md").write_text(corpo, encoding="utf-8")
        _, _, buracos = a.ler(self.saida)
        ausentes = [b for b in buracos if b.startswith("dimensao ") and b.endswith(
            "ausente (sem cobertura, exclusao justificada ou NAO_MEDIDO)")]
        self.assertEqual(len(a.DIMENSOES) - 1, len(ausentes), buracos)
        self.assertFalse(any(b.startswith(f"dimensao {primeira}:") for b in buracos), buracos)
        dossie = a.dossie(self.saida)
        self.assertIn("Dimensoes resolvidas: 1 de 16", dossie)

    def test_cli_preparar_infere_completo_pelo_pedido_sem_escopo(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            saida = Path(tmp) / "saida"
            r = subprocess.run([sys.executable, str(ROOT / "engstack.py"), "auditoria", "preparar",
                                "--alvo", str(self.alvo), "--saida", str(saida),
                                "--pedido", "Faça uma auditoria completa de todo o projeto"],
                               capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(0, r.returncode, r.stderr)
            plano = json.loads((saida / "plano.json").read_text(encoding="utf-8"))
            self.assertEqual("completo", plano["escopo"])
            self.assertEqual(set(a.DIMENSOES), set(plano["dimensoes"]))
            self.assertIn("geral-dimensoes", plano["partes"])
            saida2 = Path(tmp) / "saida2"
            r2 = subprocess.run([sys.executable, str(ROOT / "engstack.py"), "auditoria", "preparar",
                                 "--alvo", str(self.alvo), "--saida", str(saida2),
                                 "--pedido", "Faça uma auditoria completa de todo o projeto",
                                 "--escopo", "delimitado"],
                                capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(0, r2.returncode, r2.stderr)
            plano2 = json.loads((saida2 / "plano.json").read_text(encoding="utf-8"))
            self.assertEqual("delimitado", plano2["escopo"])
            self.assertNotIn("geral-dimensoes", plano2["partes"])



    @unittest.skipUnless(os.name == "nt", "cmd /c com aspas internas e especifico do Windows")
    def test_rodar_testes_windows_cmd_c_executa_comando_com_aspas(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            alvo = Path(tmpdir)
            cmd = f'cmd /c "{sys.executable} -c \\"print(40 + 2)\\""'
            res = a._rodar_testes(alvo, cmd, 15)
            self.assertEqual(0, res["codigo"], res)
            self.assertEqual("PASSOU", res["situacao"], res)
            self.assertIn("42", res["fim"], res)

    def test_preparar_com_teste_que_nao_executou_nao_diz_ja_rodado(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            base = Path(tmpdir)
            alvo = base / "proj"
            alvo.mkdir()
            (alvo / "app.py").write_text("x = 1\n", encoding="utf-8")
            saida = base / "out"
            a.preparar(alvo, saida, testes="comando_inexistente_xyz_999", limite=5)
            pedido = (saida / "pedidos" / "parte-01.md").read_text(encoding="utf-8")
            self.assertIn("nao concluiram", pedido)
            self.assertNotIn("codigo None", pedido)

    def test_dimensao_com_entrada_valida_e_invalida_nao_conta_como_resolvida(self):
        plano = {"escopo": "completo", "dimensoes": dict(a.DIMENSOES)}
        respostas = {
            "geral-dimensoes": {"dimensoes": [{"id": "uso-real", "estado": "COBERTO", "prova": "teste de ponta a ponta executado", "parte": "geral-dimensoes"}]},
            "parte-01": {"dimensoes": [{"id": "uso-real", "estado": "EXCLUIDO", "prova": "nao", "parte": "parte-01"}]},
        }
        resumo, problemas = a._validar_dimensoes(plano, respostas)
        self.assertEqual("invalido", resumo["uso-real"]["estado"])
        self.assertTrue(any("uso-real" in p for p in problemas))

if __name__ == "__main__":
    unittest.main()
