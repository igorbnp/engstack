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
    "ficha-tarefa.yaml",
    "errata.md",
    "revisao.md",
    "prova.json",
]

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

    def test_doctor_escopo_nao_confunde_versao_com_uso(self) -> None:
        proc = _run_cli("doctor", "--json")
        self.assertEqual(proc.returncode, 0)
        data = json.loads(proc.stdout)
        self.assertEqual(data["escopo"], "preflight_minimo")
        by_item = {item["item"]: item for item in data["itens"]}
        for tool in ("git", "node", "godot", "playwright"):
            self.assertEqual(by_item[tool]["escopo"], "versao_cli")
            self.assertEqual(by_item[tool]["uso_funcional"], "NAO_MEDIDO")
        self.assertEqual(by_item["sqlite-fts5"]["escopo"], "consulta_fts5")
        self.assertEqual(by_item["python"]["escopo"], "versao_runtime")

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
            self.assertIn("veredito: LIMPO", proc.stdout)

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


if __name__ == "__main__":
    unittest.main()
