"""Testes da camada raiz, CLI, skills, templates e integracoes do Engstack."""

from __future__ import annotations

import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import types
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
CLI = ROOT / "engstack.py"

EXPECTED_SKILLS = [
    "orquestrar",
    "pesquisar",
    "planejar",
    "construir",
    "criar",
    "auditar",
    "revisar",
    "provar",
    "memoria",
    "seguranca",
    "enxugar",
    "otimizar-ia",
]

EXPECTED_TEMPLATES = [
    "contrato.md",
    "adr.md",
    "ficha-tarefa.json",
    "errata.md",
    "revisao.md",
    "prova.json",
    "critica.md",
    "decisao.html",
]

LIMITE_BYTES_SKILLS = 68447
LIMITE_CHARS_DESCRICOES = 1664

EXPECTED_INTEGRACOES = [
    "principios.md",
    "entrada-minima.md",
    "codex.md",
    "claude.md",
    "opencode.md",
    "t3-code.md",
    "testar.md",
]


def _run_cli(*args: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-B", "-X", "utf8", str(CLI), *args],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
        check=False,
    )


def _owned_files() -> list[Path]:
    files = [
        ROOT / "AGENTS.md",
        ROOT / "README.md",
        ROOT / "LICENSE",
        ROOT / "engstack.py",
        ROOT / "testes" / "test_cli.py",
    ]
    files.extend(ROOT / "skills" / name / "SKILL.md" for name in EXPECTED_SKILLS)
    files.extend([
        ROOT / "skills" / "seguranca" / "prontidao.md",
        ROOT / "skills" / "provar" / "chaos.md",
    ])
    files.extend(sorted((ROOT / "perfis").glob("*.md")))
    files.extend(ROOT / "templates" / name for name in EXPECTED_TEMPLATES)
    files.extend(ROOT / "integracoes" / name for name in EXPECTED_INTEGRACOES)
    return files


class TestEngstackCLI(unittest.TestCase):
    def test_doctor_json_passa_e_nao_falha_por_opcionais(self) -> None:
        proc = _run_cli("doctor", "--json")
        self.assertEqual(proc.returncode, 0, msg=proc.stderr or proc.stdout)
        data = json.loads(proc.stdout)
        self.assertEqual(data["status"], "PASSOU")

        por_item = {item["item"]: item for item in data["itens"]}
        for req in ("python", "git", "sqlite-fts5"):
            self.assertIn(req, por_item)
            self.assertEqual(por_item[req]["status"], "PASSOU")

        for opt in ("node", "godot", "playwright"):
            self.assertIn(opt, por_item)
            self.assertIn(por_item[opt]["status"], {"PASSOU", "NAO_MEDIDO"})

        # Os dois grupos de assercoes devem examinar o mesmo preflight JSON.
        # A prova textual independente continua no teste seguinte.
        self.assertEqual(data["escopo"], "preflight_minimo")
        for tool in ("git", "node", "godot", "playwright"):
            self.assertEqual(por_item[tool]["escopo"], "versao_cli")
            self.assertEqual(por_item[tool]["uso_funcional"], "NAO_MEDIDO")
        self.assertEqual(por_item["sqlite-fts5"]["escopo"], "consulta_fts5")
        self.assertEqual(por_item["python"]["escopo"], "versao_runtime")

    def test_doctor_texto(self) -> None:
        proc = _run_cli("doctor")
        self.assertEqual(proc.returncode, 0, msg=proc.stderr or proc.stdout)
        self.assertIn("engstack doctor: PASSOU", proc.stdout)
        self.assertIn("preflight minimo; nao valida a tarefa", proc.stdout)
        self.assertIn("uso funcional: NAO_MEDIDO", proc.stdout)

    def test_route_modo_livre_desativa_metodo(self) -> None:
        proc = _run_cli(
            "route",
            "--intencao",
            "construir",
            "--risco",
            "alto",
            "--perfil",
            "servico",
            "--modo",
            "livre",
            "--json",
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(data["modo"], "livre")
        self.assertFalse(data["metodo_ativo"])
        self.assertFalse(data["memoria_ativa"])
        self.assertFalse(data["orquestracao_ativa"])
        self.assertIsNone(data["nivel_pesquisa"])
        self.assertEqual(data["skills"], [])
        self.assertEqual(data["provas_minimas"], [])
        self.assertIn("Modo Livre", data["aviso"])

    def test_route_modo_rapido_minimo(self) -> None:
        proc = _run_cli(
            "route",
            "--intencao",
            "construir",
            "--risco",
            "baixo",
            "--modo",
            "rapido",
            "--json",
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(data["modo"], "rapido")
        self.assertTrue(data["metodo_ativo"])
        self.assertFalse(data["memoria_ativa"])
        self.assertEqual(data["skills"], ["construir"])
        self.assertEqual(data["nivel_pesquisa"], 0)

    def test_route_niveis_de_pesquisa_0_1_2(self) -> None:
        casos = [
            ("construir", "baixo", 0),
            ("construir", "medio", 1),
            ("construir", "alto", 2),
            ("pesquisar", "baixo", 1),
            ("pesquisar", "alto", 2),
            ("auditar", "medio", 2),
            ("enxugar", "medio", 1),
            ("otimizar-ia", "alto", 2),
        ]
        for intencao, risco, esperado in casos:
            with self.subTest(intencao=intencao, risco=risco):
                proc = _run_cli(
                    "route",
                    "--intencao",
                    intencao,
                    "--risco",
                    risco,
                    "--modo",
                    "casa",
                    "--json",
                )
                self.assertEqual(proc.returncode, 0, msg=proc.stderr)
                data = json.loads(proc.stdout)
                self.assertEqual(data["nivel_pesquisa"], esperado)
                self.assertTrue(data["memoria_ativa"])
                if risco == "alto":
                    self.assertIn("orquestrar", data["skills"])
                    self.assertIn("pesquisar", data["skills"])

    def test_route_rejeita_intencao_invalida(self) -> None:
        proc = _run_cli("route", "--intencao", "inexistente")
        self.assertEqual(proc.returncode, 2)

    def test_route_perfil_e_saida_texto(self) -> None:
        proc = _run_cli(
            "route",
            "--intencao",
            "criar",
            "--risco",
            "medio",
            "--perfil",
            "web",
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        self.assertIn("nivel de pesquisa: 1", proc.stdout)
        self.assertIn("perfil: web (perfis/web.md", proc.stdout)

    def test_delegacao_lazy_import_ausente_e_sucesso(self) -> None:
        sys.path.insert(0, str(ROOT))
        try:
            import engstack  # type: ignore[import-not-found]
        finally:
            if str(ROOT) in sys.path:
                sys.path.remove(str(ROOT))

        stderr_buf = io.StringIO()
        with mock.patch("importlib.import_module", side_effect=ModuleNotFoundError("sem modulo")):
            with redirect_stderr(stderr_buf):
                code = engstack.main(["check", "--repo", "."])
            self.assertEqual(code, 2)
        self.assertIn("indisponivel", stderr_buf.getvalue())

        fake_mod = types.SimpleNamespace(cli_proof=mock.Mock(return_value=0))
        with mock.patch("importlib.import_module", return_value=fake_mod):
            code = engstack.main(["proof", "verify", "--arquivo", "prova.json"])
            self.assertEqual(code, 0)
            fake_mod.cli_proof.assert_called_once_with(["verify", "--arquivo", "prova.json"])

        fake_err = types.SimpleNamespace(cli_errata=mock.Mock(return_value=0))
        with mock.patch("importlib.import_module", return_value=fake_err):
            code = engstack.main(["errata", "verificar", "--registro", "errata.json"])
            self.assertEqual(code, 0)
            fake_err.cli_errata.assert_called_once_with(["verificar", "--registro", "errata.json"])

        fake_mem = types.SimpleNamespace(cli_memoria=mock.Mock(return_value=0))
        with mock.patch("importlib.import_module", return_value=fake_mem):
            code = engstack.main(["memoria", "buscar", "termo"])
            self.assertEqual(code, 0)
            fake_mem.cli_memoria.assert_called_once_with(["buscar", "termo"])

        fake_scan = types.SimpleNamespace(cli_scan=mock.Mock(return_value=0))
        with mock.patch("importlib.import_module", return_value=fake_scan):
            code = engstack.main(["audit-skill", "skills/criar"])
            self.assertEqual(code, 0)
            fake_scan.cli_scan.assert_called_once()
            self.assertEqual(fake_scan.cli_scan.call_args[0][0].pasta, "skills/criar")

        fake_pub = types.SimpleNamespace(cli_publicar=mock.Mock(return_value=0))
        with mock.patch("importlib.import_module", return_value=fake_pub):
            code = engstack.main(["publicar", "--repo", ".", "--destino", "out", "--allowlist", "allow.txt"])
            self.assertEqual(code, 0)
            fake_pub.cli_publicar.assert_called_once()


class TestEngstackDocumentos(unittest.TestCase):
    def test_agents_md_curto_e_declara_3_modos(self) -> None:
        texto = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        linhas = texto.splitlines()
        self.assertLess(len(linhas), 60, f"AGENTS.md tem {len(linhas)} linhas (maximo < 60)")
        for termo in ("Modo Casa", "Modo Rapido", "Modo Livre", "opcional", "nao use a casa"):
            self.assertIn(termo, texto)

    def test_agents_md_declara_git_e_versionamento_pelo_agente(self) -> None:
        texto = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("## Git e versionamento", texto)
        self.assertIn("obrigacao do agente", texto)
        self.assertIn("SemVer", texto)

    def test_license_mit_sem_nome_pessoal(self) -> None:
        texto = (ROOT / "LICENSE").read_text(encoding="utf-8")
        self.assertIn("MIT License", texto)
        self.assertRegex(texto, r"\AMIT License\n\nCopyright \(c\) 2026 Engstack Contributors\n\n")
        # Fixe o texto MIT aprovado inteiro: atribuicoes extras podem vir ate no rodape.
        self.assertEqual(
            hashlib.sha256(texto.encode("utf-8")).hexdigest(),
            "52cb4eee23557906cfb856594197b3eafd48d3433d55899a599a2ad626a3460d",
        )

    def test_pedido_amplo_e_regra_do_exemplo_chegam_a_qualquer_cliente(self) -> None:
        agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        for termo in ("Pedido lido por inteiro", "nem molde", "nao amplia autorizacao", "skills/auditar/SKILL.md"):
            self.assertIn(termo, agents)

    def test_todo_link_e_caminho_citado_nas_skills_existe(self) -> None:
        quebrados = []
        for doc in [*ROOT.glob("skills/**/*.md"), *ROOT.glob("integracoes/*.md"), *ROOT.glob("perfis/*.md"),
                    ROOT / "README.md", ROOT / "AGENTS.md"]:
            for alvo, secao in re.findall(r"\]\((?!https?:|mailto:)([^)#\s]*)(?:#([^)\s]+))?", doc.read_text(encoding="utf-8")):
                destino = doc.parent / alvo if alvo else doc
                if not destino.exists():
                    quebrados.append(f"{doc.relative_to(ROOT).as_posix()} -> {alvo}")
                elif secao and destino.suffix == ".md":
                    titulos = re.findall(r"^#+ +(.+?) *$", destino.read_text(encoding="utf-8"), re.M)
                    ancoras = {re.sub(r"[^\w\- ]", "", t.lower()).replace(" ", "-") for t in titulos}
                    if secao.lower() not in ancoras:
                        quebrados.append(f"{doc.relative_to(ROOT).as_posix()} -> {alvo}#{secao}")
        self.assertEqual(quebrados, [])

    def test_skills_validas(self) -> None:
        skills_dir = ROOT / "skills"
        encontradas = sorted(p.name for p in skills_dir.iterdir() if p.is_dir())
        self.assertEqual(encontradas, sorted(EXPECTED_SKILLS))

        for nome in EXPECTED_SKILLS:
            path = skills_dir / nome / "SKILL.md"
            self.assertTrue(path.is_file(), f"Ausente: {path}")
            texto = path.read_text(encoding="utf-8")
            self.assertTrue(texto.startswith("---\n"), f"Sem frontmatter: {path}")
            self.assertIn(f"name: {nome}\n", texto)
            self.assertIn("description: ", texto)
            self.assertIn("## Quando usar", texto)
            self.assertIn("## Quando NAO usar", texto)
            self.assertIn("## Prova de pronto", texto)
            linhas = len(texto.splitlines())
            self.assertGreaterEqual(linhas, 30, f"{nome} curta demais ({linhas} linhas)")
            self.assertLessEqual(linhas, 85, f"{nome} longa demais ({linhas} linhas)")

    def test_frontmatter_de_skills_valido_sem_dependencia_externa(self) -> None:
        for nome in EXPECTED_SKILLS:
            with self.subTest(skill=nome):
                texto = (ROOT / "skills" / nome / "SKILL.md").read_text(encoding="utf-8")
                self.assertTrue(texto.startswith("---\n"), nome)
                bloco = texto.split("---", 2)[1]
                campos = {}
                for linha in bloco.strip().splitlines():
                    chave, sep, valor = linha.partition(":")
                    self.assertTrue(sep and valor.startswith(" "), f"{nome}: frontmatter invalido: {linha}")
                    valor = valor.strip()
                    if not valor.startswith(("'", '"')):
                        self.assertNotIn(": ", valor, f"{nome}: ': ' em escalar sem aspas quebra YAML")
                    campos[chave] = valor
                self.assertEqual({"name", "description"}, set(campos), nome)
                self.assertEqual(nome, campos["name"])
                self.assertTrue(campos["description"], nome)

    def test_skills_portateis_respeitam_autorizacao_explicita(self) -> None:
        for rel in ("skills/construir/SKILL.md", "skills/orquestrar/SKILL.md", "skills/otimizar-ia/SKILL.md"):
            with self.subTest(arquivo=rel):
                texto = _texto(rel)
                for frase in ("autonomia da casa", "autorizada pelo dono", "autorizado pelo dono",
                              "gasta cota do dono", "sem esperar o dono"):
                    self.assertNotIn(frase, texto)
                self.assertIn("autorizacao explicita do usuario ou do projeto", texto)
                if rel.endswith("orquestrar/SKILL.md"):
                    item5 = next((l for l in texto.splitlines() if l.startswith("5. Acione o **Revisor Independente**")), "")
                    self.assertIn("`AGENTS.md` do projeto", item5)
                    self.assertIn("regra unica", item5)
                    self.assertNotIn("usuario", item5)

    def test_doctor_avisa_da_versao_do_sqlite_com_defeito(self) -> None:
        import engstack
        for versao, avisa in (((3, 45, 1), True), ((3, 51, 2), True), ((3, 51, 3), False), ((3, 50, 7), False), ((3, 50, 6), True), ((3, 44, 6), False), ((3, 53, 0), False)):
            self.assertEqual(avisa, bool(engstack._aviso_wal(versao)), versao)

    def test_manifesto_do_repertorio_bate(self) -> None:
        pasta = ROOT / "docs" / "repertorio" / "automacao-entrega"
        for linha in (pasta / "MANIFEST.sha256").read_text(encoding="utf-8").splitlines():
            esperado, nome = linha.split()
            self.assertEqual(esperado, hashlib.sha256((pasta / nome).read_bytes().replace(b"\r\n", b"\n")).hexdigest(), nome)

    def test_6_templates_validos(self) -> None:
        tpl_dir = ROOT / "templates"
        encontrados = sorted(p.name for p in tpl_dir.iterdir() if p.is_file())
        self.assertEqual(encontrados, sorted(EXPECTED_TEMPLATES))

    def test_peso_e_descricoes_de_skills(self) -> None:
        skills_dir = ROOT / "skills"
        pastas = sorted(p.name for p in skills_dir.iterdir() if p.is_dir())
        self.assertEqual(len(pastas), 12)
        self.assertEqual(pastas, sorted(EXPECTED_SKILLS))

        total_bytes = 0
        total_descricoes = 0
        links_quebrados = []
        for nome in pastas:
            path = skills_dir / nome / "SKILL.md"
            bruto = path.read_bytes()
            texto = bruto.decode("utf-8")
            total_bytes += len(bruto)

            bloco = texto.split("---", 2)[1]
            campos = {}
            for linha in bloco.strip().splitlines():
                chave, sep, valor = linha.partition(":")
                self.assertTrue(sep and valor.startswith(" "), f"{nome}: frontmatter invalido: {linha}")
                campos[chave] = valor.strip()
            self.assertEqual(campos.get("name"), nome)
            descricao = campos.get("description", "")
            self.assertTrue(
                descricao.startswith(("Use ao ", "Use para ")),
                f"{nome}: description deve comecar com 'Use ao ' ou 'Use para ': {descricao[:40]!r}",
            )
            total_descricoes += len(descricao)

            for alvo in re.findall(r"\]\((?!https?:|mailto:)([^)#\s]*)(?:#[^)\s]+)?\)", texto):
                if alvo and not (path.parent / alvo).exists():
                    links_quebrados.append(f"{nome} -> {alvo}")

        self.assertLessEqual(total_bytes, LIMITE_BYTES_SKILLS, f"soma dos 12 SKILL.md = {total_bytes} bytes")
        self.assertLessEqual(total_descricoes, LIMITE_CHARS_DESCRICOES,
                             f"soma das 12 descriptions = {total_descricoes} chars")
        self.assertEqual(links_quebrados, [])

    def test_template_decisao_offline(self) -> None:
        from html.parser import HTMLParser

        path = ROOT / "templates" / "decisao.html"
        self.assertTrue(path.is_file(), "templates/decisao.html ausente")
        texto = path.read_text(encoding="utf-8")
        minusculo = texto.lower()

        self.assertTrue(texto.startswith("<!DOCTYPE html>"))
        self.assertIn('<html lang="pt-BR">', texto)
        self.assertIn('<meta charset="utf-8">', texto)

        estilo = re.search(r"<style[^>]*>(.*?)</style>", texto, re.S)
        self.assertIsNotNone(estilo, "faltou bloco <style>")
        self.assertIn("@media print", estilo.group(1))
        self.assertRegex(
            estilo.group(1),
            r"section\s*\{[^}]*min-width: *0",
            "section precisa de min-width: 0 para nao estourar viewport estreito",
        )
        self.assertRegex(
            estilo.group(1),
            r"\.tabela-envoltoria\s*\{[^}]*overflow-x: *auto",
            "tabela precisa rolar dentro do container",
        )

        for proibido in ("<script", "<link", "@import", "fetch(", "http://", "https://"):
            self.assertNotIn(proibido, minusculo, f"conteudo nao offline: {proibido}")
        for atributo in ("href=", "src="):
            self.assertNotIn(atributo, minusculo, f"referencia externa: {atributo}")

        void = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}

        class Coletor(HTMLParser):
            def __init__(self) -> None:
                super().__init__(convert_charrefs=True)
                self.pilha: list[str] = []
                self.erros: list[str] = []
                self.doctype: str | None = None
                self.tags: list[str] = []
                self.html_attrs: dict[str, str | None] = {}

            def handle_decl(self, decl: str) -> None:
                self.doctype = decl

            def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
                self.tags.append(tag)
                if tag == "html":
                    self.html_attrs = dict(attrs)
                if tag not in void:
                    self.pilha.append(tag)

            def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
                self.tags.append(tag)
                if tag == "html":
                    self.html_attrs = dict(attrs)

            def handle_endtag(self, tag: str) -> None:
                if tag in void:
                    return
                if not self.pilha or self.pilha[-1] != tag:
                    self.erros.append(f"fechamento de <{tag}> nao combina com {self.pilha[-1:]}")
                else:
                    self.pilha.pop()

        coletor = Coletor()
        coletor.feed(texto)
        coletor.close()
        self.assertEqual((coletor.doctype or "").lower(), "doctype html")
        self.assertEqual(coletor.html_attrs.get("lang"), "pt-BR")
        self.assertEqual(coletor.erros, [])
        self.assertEqual(coletor.pilha, [], "tags abertas sem fechamento")
        for tag in ("html", "head", "body", "style", "main", "section", "table"):
            self.assertIn(tag, coletor.tags, f"tag semantica ausente: <{tag}>")

        for termo in ("Pergunta", "Status", "Fato verificado", "Premissa", "Manter", "Corrigir",
                      "Substituir", "Critério comum", "Perdas", "Custo", "Porta de mão única",
                      "Evidência", "Contraprova", "NAO_MEDIDO", "Escolha do dono"):
            self.assertIn(termo, texto, f"bloco obrigatorio ausente: {termo}")

    def test_modelo_ficha_tarefa_json_e_lido_pela_cli(self) -> None:
        proc = _run_cli("memoria", "tarefa", "ler", "--arquivo", "templates/ficha-tarefa.json")
        self.assertEqual(proc.returncode, 0, msg=proc.stderr or proc.stdout)

    def test_template_prova_fluxo_e_stale(self) -> None:
        # Exercita o template real pela CLI, inclusive a resolucao de cwd
        # fora da raiz. A adulteracao ocorre somente na copia descartavel.
        with tempfile.TemporaryDirectory(prefix="engstack prova á ") as tmp:
            base = Path(tmp).resolve()
            for relativo in ("templates/prova.json", "engstack.py", "testes/test_cli.py"):
                destino = base / relativo
                destino.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / relativo, destino)
            spec = base / "templates" / "prova.json"
            recibo = base / "recibo.json"

            env = None
            if sys.platform.startswith("linux"):
                # Contraprova: PATH só oferece python3 e git; nunca "python".
                bin_dir = base / "bin"
                bin_dir.mkdir()
                (bin_dir / "python3").symlink_to(sys.executable)
                git = shutil.which("git")
                self.assertIsNotNone(git)
                (bin_dir / "git").symlink_to(git)
                env = {**os.environ, "PATH": str(bin_dir)}
                self.assertIsNone(shutil.which("python", path=env["PATH"]))

            ins = _run_cli("proof", "inspect", str(spec), "--json", env=env)
            self.assertEqual(ins.returncode, 0, msg=ins.stderr)
            dados = json.loads(ins.stdout)
            self.assertEqual(dados["status"], "INSPECTED")
            self.assertEqual(Path(dados["cwd"]), base)
            self.assertEqual(set(dados["inputs"]), {"engstack.py", "testes/test_cli.py"})
            # Um argv especifico, com casos positivo e negativo, sem recursao
            # na suite que verifica o proprio template.
            self.assertEqual(dados["comando"], [
                str(Path(sys.executable)), "-B", "-m", "unittest",
                "testes.test_cli.TestEngstackCLI.test_route_modo_rapido_minimo",
                "testes.test_cli.TestEngstackCLI.test_route_rejeita_intencao_invalida",
            ])

            run = _run_cli("proof", "run", str(spec), "--approve", dados["token"],
                           "--receipt", str(recibo), "--json", env=env)
            self.assertEqual(run.returncode, 0, msg=run.stderr or run.stdout)
            self.assertEqual(json.loads(run.stdout)["status"], "PASS")

            ver = _run_cli("proof", "verify", str(spec), "--receipt", str(recibo), "--json", env=env)
            self.assertEqual(ver.returncode, 0, msg=ver.stderr or ver.stdout)
            self.assertEqual(json.loads(ver.stdout)["status"], "VALID")

            with (base / "engstack.py").open("ab") as arq:
                arq.write(b"\n# input modificado apos a prova\n")
            stale = _run_cli("proof", "verify", str(spec), "--receipt", str(recibo), "--json", env=env)
            self.assertEqual(stale.returncode, 1, msg=stale.stderr or stale.stdout)
            dados_stale = json.loads(stale.stdout)
            self.assertEqual(dados_stale["status"], "STALE")
            self.assertIn("input alterado ou ausente: engstack.py", dados_stale["motivos"])

    def test_7_integracoes_validas(self) -> None:
        int_dir = ROOT / "integracoes"
        encontradas = sorted(p.name for p in int_dir.iterdir() if p.is_file())
        self.assertEqual(encontradas, sorted(EXPECTED_INTEGRACOES))

        testar = (int_dir / "testar.md").read_text(encoding="utf-8")
        self.assertIn("8 Testes", testar)
        for n in range(1, 9):
            self.assertIn(f"| {n} |", testar)
        for g in range(1, 6):
            self.assertIn(f"| G{g} |", testar)

    def test_arquivos_citados_em_comandos_da_documentacao_existem(self) -> None:
        """Instrucao que aponta para arquivo removido so aparece quando alguem tenta seguir."""
        faltam = []
        for doc in [*ROOT.glob("**/*.md")]:
            texto = doc.read_text(encoding="utf-8")
            for bloco in re.findall(r"```(?:sh|bash|powershell)?\n(.*?)```", texto, re.S):
                for alvo in re.findall(r"^\s*python[\d.]*\s+(?:-[A-Za-z]+\s+)*([\w./-]+\.py)", bloco, re.M):
                    if not ((ROOT / alvo).exists() or (doc.parent / alvo).exists()):
                        faltam.append(f"{doc.relative_to(ROOT).as_posix()} -> {alvo}")
        self.assertEqual(faltam, [])

    def test_guias_modulares_sob_demanda_e_audit_skill_limpo(self) -> None:
        prontidao = (ROOT / "skills" / "seguranca" / "prontidao.md").read_text(encoding="utf-8")
        for bloco in ("Bloco A", "Bloco B", "Bloco C", "Bloco D", "Bloco E", "Bloco F"):
            self.assertIn(bloco, prontidao)
        for termo in ("SSRF", "IDOR", "anti-replay", "Rate limit", "circuit breaker", "N+1", "streams", "Golden Signals", "alertas trash", "tokens de IA", "LGPD"):
            self.assertIn(termo, prontidao)

        chaos = (ROOT / "skills" / "provar" / "chaos.md").read_text(encoding="utf-8")
        for termo in ("KILLED", "SURVIVED", "INCONCLUSIVE", "defense-lawyer", "100% sintéticos"):
            self.assertIn(termo, chaos)

        for nome in EXPECTED_SKILLS:
            proc = _run_cli("audit-skill", str(ROOT / "skills" / nome))
            self.assertEqual(proc.returncode, 0, msg=f"audit-skill falhou em {nome}:\n{proc.stdout}\n{proc.stderr}")
            self.assertIn("veredito: SEM_ACHADOS", proc.stdout)

    def test_zero_caminhos_hardcoded_ou_referencias_proibidas(self) -> None:
        win_drive = re.compile(r"[A-Za-z]:" + chr(92) * 2)
        unix_home = "/ho" + "me/"
        term_a = "run" + "stack"
        term_b = "for" + "gejo"

        for path in _owned_files():
            texto = path.read_text(encoding="utf-8")
            with self.subTest(arquivo=str(path.relative_to(ROOT))):
                self.assertIsNone(win_drive.search(texto), f"Caminho Windows hardcoded em {path}")
                self.assertNotIn(unix_home, texto, f"Caminho Unix hardcoded em {path}")
                self.assertNotIn(term_a, texto.lower(), f"Referencia proibida em {path}")
                self.assertNotIn(term_b, texto.lower(), f"Referencia proibida em {path}")


DOCS_DOCUMENTACAO = ROOT / "docs" / "repertorio" / "documentacao"
DOCS_EXPERIMENTOS = DOCS_DOCUMENTACAO / "experimentos"


class TestCorrecoesDeDocumentacao(unittest.TestCase):
    """Cada teste falha pelo defeito relatado na conferencia e passa so com a correcao."""

    def test_guia_nomeia_interpretador_no_windows(self) -> None:
        guia = (DOCS_EXPERIMENTOS / "guia-atual.md").read_text(encoding="utf-8")
        self.assertIn("Python was not found", guia)
        self.assertIn("caminho completo", guia)

    def test_replay_declara_que_nao_testa_o_nome_digitado(self) -> None:
        pesquisa = (DOCS_DOCUMENTACAO / "pesquisa.md").read_text(encoding="utf-8")
        self.assertIn("sys.executable", pesquisa)
        self.assertNotIn("python3 -B provar.py", pesquisa)
        proc = subprocess.run([sys.executable, "-B", "provar.py"], cwd=str(DOCS_EXPERIMENTOS),
                              capture_output=True, text=True, encoding="utf-8", check=False)
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_ficha_aponta_saida_json_do_provar_sem_recibo(self) -> None:
        ficha = (DOCS_DOCUMENTACAO / "README.md").read_text(encoding="utf-8")
        self.assertNotIn("recibo", ficha)
        self.assertIn("provar.py", ficha)
        self.assertIn("rejeita_orfao", ficha)
        pesquisa = (DOCS_DOCUMENTACAO / "pesquisa.md").read_text(encoding="utf-8")
        self.assertNotIn("Os recibos de", pesquisa)
        proc = subprocess.run([sys.executable, "-B", "provar.py"], cwd=str(DOCS_EXPERIMENTOS),
                              capture_output=True, text=True, encoding="utf-8", check=False)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        for fonte in json.loads(proc.stdout)["fontes"]:
            self.assertIn("rejeita_orfao", fonte)
            self.assertIn("escopo", fonte)

    def test_ci_roda_contraprovas_do_repertorio(self) -> None:
        ci = (ROOT / ".github" / "workflows" / "qualificacao.yml").read_text(encoding="utf-8")
        self.assertIn("python -B docs/repertorio/documentacao/experimentos/test_regressao.py", ci)
        self.assertIn("python -B docs/repertorio/qualidade/testar_oraculo.py", ci)


    def test_runtime_godot_declara_ausencia_de_verificador_de_produto(self) -> None:
        doc = (ROOT / "docs" / "provas" / "runtime-godot.md").read_text(encoding="utf-8")
        self.assertIn("Não há verificador de produto para runtime Godot", doc)
        alvo = "docs/provas/exemplos/test_prova_runtime.py"
        self.assertIn(f"`{alvo}` testa o oráculo", doc)
        self.assertTrue((ROOT / alvo).is_file())


def _texto(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


class TestConferenciaIndependente(unittest.TestCase):
    """Cada teste falha hoje pelo defeito relatado na conferencia e passa so com a correcao."""

    def test_p11_1_guias_dizem_interprete_e_windows(self) -> None:
        for guia in ("claude.md", "codex.md", "opencode.md", "entrada-minima.md"):
            with self.subTest(guia=guia):
                texto = _texto(f"integracoes/{guia}")
                self.assertIn("Python 3.11 ou mais novo", texto)
                self.assertIn("-X utf8", texto)
                self.assertIn("caminho completo", texto)

    def test_p11_2_testar_aponta_registro_e_formato(self) -> None:
        secao = _texto("integracoes/testar.md").split("## Como registrar o resultado", 1)[1]
        for termo in ("Versão", "Data (UTC)", "PASSOU, FALHOU ou NAO_MEDIDO", "templates/prova.json"):
            self.assertIn(termo, secao)

    def test_p11_3_lock_e_convencao_manual_com_escopos_reais(self) -> None:
        texto = _texto("integracoes/entrada-minima.md")
        secao = texto.split("## 2. `engstack.lock`", 1)[1].split("## Evidencia", 1)[0]
        self.assertIn("convenção manual", secao)
        self.assertIn("nenhum código", secao)
        self.assertIn('"projeto"', secao)
        self.assertIn('"privado"', secao)
        self.assertNotIn('"identidade"', secao)
        self.assertNotIn('"episodios"', secao)

    def test_p11_4_excecao_do_clique_na_frase_da_ia(self) -> None:
        linha = next(l for l in _texto("integracoes/t3-code.md").splitlines() if "**Manejo pela IA:**" in l)
        self.assertIn("exceção", linha)
        self.assertIn("mover", linha)
        self.assertIn("clique", linha)

    def test_p11_5_modo_livre_mantem_segredos_e_relato(self) -> None:
        texto = _texto("AGENTS.md")
        self.assertIn("Modo Livre não desliga a proteção de segredos", texto)
        self.assertIn("a honestidade do relato", texto)

    def test_p11_6_p12_7_8_9_perfis_manuais_dizem_no_inicio(self) -> None:
        for perfil in ("android", "biblioteca", "godot", "servico", "entrega"):
            with self.subTest(perfil=perfil):
                texto = _texto(f"perfis/{perfil}.md")
                self.assertIn("Conferência manual: sem verificador no núcleo", texto)
                self.assertIn("NAO_MEDIDO", texto)

    def test_p12_2_teste_pulado_nao_e_passou(self) -> None:
        self.assertIn("Teste pulado (skip) conta como `NAO_MEDIDO`", _texto("perfis/entrega.md"))

    def test_p12_5_zip_reprodutivel_por_so(self) -> None:
        texto = _texto("perfis/entrega.md")
        self.assertIn("reprodutível por sistema operacional, não entre sistemas", texto)
        self.assertIn("create_system", texto)

    def test_p09_9_quatro_canais_conferidos_por_quem_revisa(self) -> None:
        for rel in ("AGENTS.md", "skills/pesquisar/SKILL.md"):
            with self.subTest(arquivo=rel):
                texto = _texto(rel)
                self.assertIn("conferidos por quem revisa", texto)
                self.assertIn("sem comando mecânico", texto)

    def test_p01_1_readme_perfis_e_contrato_amarrados_ao_codigo(self) -> None:
        import engstack

        texto = _texto("README.md")
        self.assertIn("Os 8 perfis aceitos por `route --perfil`", texto)
        self.assertIn("`entrega.md` é o contrato de entrega, não um perfil", texto)
        arquivos = {p.stem for p in (ROOT / "perfis").glob("*.md")} - {"entrega"}
        self.assertEqual(set(engstack.PERFIS), arquivos)
        secao = texto.split("## Os 8 perfis", 1)[1].split("## Os 4 espacos", 1)[0]
        for nome in engstack.PERFIS:
            self.assertIn(f"`{nome}`", secao)

    def test_p01_2_ci_portavel_registra_que_o_relato_e_antigo(self) -> None:
        texto = _texto("docs/provas/ci-portavel.md")
        self.assertIn("Registro antigo", texto)
        self.assertIn("| windows-2025 · Python 3.11 | NAO_MEDIDO |", texto)
        self.assertIn("Run id da rodada atual: pendente", texto)

    def test_p01_7_regressao_so_como_guardrail(self) -> None:
        texto = _texto("docs/provas/ciclo-contrato.md")
        self.assertIn("vale só para a proteção (guardrail), não para a métrica primária", texto)

    def test_p02_2_p04_3_p02_16_tabelas_sem_recibo_declaradas(self) -> None:
        frase = "medicao historica, sem recibo guardado: refaca antes de usar como numero"
        for rel, minimo in (("docs/provas/estados-compostos.md", 1),
                            ("docs/provas/runtime-godot.md", 1),
                            ("docs/repertorio/desempenho/ensaios.md", 3)):
            with self.subTest(arquivo=rel):
                self.assertGreaterEqual(_texto(rel).count(frase), minimo)

    def test_p02_6_preflight_escopo_ligado_a_skill(self) -> None:
        self.assertIn("preflight-escopo.md", _texto("skills/provar/SKILL.md"))

    def test_p02_15_arquitetura_compara_json_parseado(self) -> None:
        texto = _texto("docs/repertorio/arquitetura/pesquisa.md")
        self.assertIn("JSON parseado", texto)
        self.assertNotIn("diff -u", texto)

    def test_p04_4_receita_sem_var_tmp_tmpdir_nem_python3(self) -> None:
        texto = _texto("docs/repertorio/desempenho/ensaios.md")
        for proibido in ("/var/tmp", "TMPDIR", "python3"):
            self.assertNotIn(proibido, texto)
        self.assertIn("-I -B", texto)

    def test_p02_3_p02_4_p02_5_sonda_chromium_confere_python_e_separa_erros(self) -> None:
        texto = _texto("docs/provas/estados-compostos.mjs")
        self.assertIn("pathToFileURL(", texto)
        self.assertIn("sys.version_info", texto)
        self.assertLess(texto.index("sys.version_info"), texto.index("for(const variant of ['limite','sobreposto'])"))
        self.assertNotIn("catch{console.error('NAO_MEDIDO: Chromium/Playwright indisponível", texto)
        self.assertNotIn("code==='ENOENT'", texto)

    def test_p03_1_ensaio_de_entrega_grava_lf_igual_ao_recibo(self) -> None:
        pasta = ROOT / "docs" / "repertorio" / "automacao-entrega"
        proc = subprocess.run([sys.executable, "-I", "-B", str(pasta / "ensaios.py")],
                              capture_output=True, timeout=120, check=True)
        self.assertNotIn(b"\r", proc.stdout)
        self.assertEqual(proc.stdout, (pasta / "recibo.json").read_bytes())

    def test_p04_1_p04_2_verificador_aceita_utf8_e_sem_recibo_sai_2(self) -> None:
        pasta = ROOT / "docs" / "repertorio" / "desempenho"
        with tempfile.TemporaryDirectory(prefix="engstack perf ") as tmp:
            novo = Path(tmp) / "novo.json"
            gera = subprocess.run([sys.executable, "-I", "-B", str(pasta / "experimentos.py")],
                                  capture_output=True, timeout=600, check=True)
            novo.write_bytes(gera.stdout)
            ok = subprocess.run([sys.executable, "-X", "utf8", "-I", "-B", str(pasta / "verificar.py"), str(novo)],
                                capture_output=True, text=True, encoding="utf-8", timeout=600, check=False)
            self.assertEqual(ok.returncode, 0, ok.stderr)
            self.assertIn("PASS:", ok.stdout)
        sem = subprocess.run([sys.executable, "-I", "-B", str(pasta / "verificar.py")],
                             capture_output=True, text=True, encoding="utf-8", timeout=60, check=False)
        self.assertEqual(sem.returncode, 2, sem.stderr)
        self.assertNotIn("Traceback", sem.stderr)


if __name__ == "__main__":
    unittest.main()
