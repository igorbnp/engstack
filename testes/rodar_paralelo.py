"""Duas faixas locais optativas; unittest serial continua canonico."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
MARK = "ENGSTACK_SUITE_RESULT="
CRITICOS = frozenset(("test_errata_concorrencia", "test_ficha_tarefa_integridade",
    "test_memoria", "test_memoria_tombstone", "test_seguranca", "test_prova_runtime"))
OUTROS = frozenset(("test_cli", "test_contrato_entrega", "test_criacao",
    "test_documento_estrutura", "test_durabilidade", "test_inteiros_json",
    "test_portabilidade", "test_prova_origem", "test_prova_outputs_novos",
    "test_prova_visual_pratica", "test_qualidade", "test_robustez_faixa_a",
    "test_roteamento_proporcional", "test_ui_direcoes", "test_suite_parallel"))
FAIXAS = (CRITICOS, OUTROS)
TIMEOUT = 300


def leaves(suite):
    for test in suite:
        if isinstance(test, unittest.TestSuite):
            yield from leaves(test)
        else:
            yield test


def load(modulos=()):
    for path in (str(ROOT), str(ROOT / "testes")):
        if path not in sys.path:
            sys.path.insert(0, path)
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromNames(modulos) if modulos else loader.discover(str(ROOT / "testes"))
    if loader.errors:
        raise ValueError("falha na descoberta: " + "\n".join(loader.errors))
    return suite


def plan(cases):
    arquivos = list((ROOT / "testes").rglob("test*.py"))
    if any(p.parent != ROOT / "testes" for p in arquivos) or {p.stem for p in arquivos} != CRITICOS | OUTROS:
        raise ValueError("arquivos de teste alterados; reveja as faixas")
    modulos = {type(t).__module__ for t in cases}
    ids = [t.id() for t in cases]
    if modulos != CRITICOS | OUTROS or len(ids) != len(set(ids)):
        raise ValueError("inventario alterado/ambiguo; reveja as faixas")
    return [(sorted(g), [t.id() for t in cases if type(t).__module__ in g]) for g in FAIXAS]


class Tracking(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.started = []

    def startTest(self, test):
        self.started.append(test.id())
        super().startTest(test)


def worker(modulos):
    if set(modulos) not in FAIXAS or len(modulos) != len(set(modulos)):
        raise ValueError("faixa invalida")
    suite = load(modulos)
    ids = [t.id() for t in leaves(suite)]
    r = unittest.TextTestRunner(resultclass=Tracking).run(suite)
    print(MARK + json.dumps(dict(ids=ids, started=r.started, run=r.testsRun,
        skips=[[t.id(), why] for t, why in r.skipped], expected=[t.id() for t, _ in r.expectedFailures],
        fail=len(r.failures), error=len(r.errors), unexpected=len(r.unexpectedSuccesses)), ensure_ascii=True))
    if ids != r.started or len(ids) != r.testsRun:
        return 2
    return 0 if r.wasSuccessful() else 1


def _unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("chave duplicada no recibo")
    return obj


def check(expected, proc):
    marks = [s[len(MARK):] for s in proc.stdout.splitlines() if s.startswith(MARK)]
    if len(marks) != 1:
        raise ValueError("recibo ausente ou duplicado")
    d = json.loads(marks[0], object_pairs_hook=_unique_object)
    if not isinstance(d, dict) or d.get("ids") != expected or d.get("started") != expected or type(d.get("run")) is not int or d["run"] != len(expected):
        raise ValueError("cobertura divergente")
    if any(type(d.get(k)) is not int or d[k] < 0 for k in ("fail", "error", "unexpected")):
        raise ValueError("contagem invalida")
    if not isinstance(d.get("skips"), list) or not all(isinstance(s, list) and len(s) == 2 and s[0] in expected and isinstance(s[1], str) for s in d["skips"]):
        raise ValueError("skip invalido")
    if not isinstance(d.get("expected"), list) or not all(t in expected for t in d["expected"]):
        raise ValueError("expected invalido")
    nao_passaram = [s[0] for s in d["skips"]] + d["expected"]
    if len(nao_passaram) != len(set(nao_passaram)):
        raise ValueError("skip/expected duplicado")
    rc = int(any(d[k] for k in ("fail", "error", "unexpected")))
    if proc.returncode != rc:
        raise ValueError("codigo e recibo divergentes")
    return d


def launch(modulos):
    cmd = [sys.executable, "-B", "-X", "utf8", str(Path(__file__).resolve()), "--worker", *modulos]
    try:
        return subprocess.run(cmd, cwd=ROOT, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
            capture_output=True, text=True, encoding="utf-8", timeout=TIMEOUT, check=False)
    except subprocess.TimeoutExpired as exc:
        def texto(s):
            return s.decode("utf-8", errors="replace") if isinstance(s, bytes) else (s or "")
        return subprocess.CompletedProcess(cmd, 2, texto(exc.stdout),
            texto(exc.stderr) + f"\nNAO_MEDIDO: faixa excedeu {TIMEOUT} s\n")
    except OSError:
        return subprocess.CompletedProcess(cmd, 2, "", "NAO_MEDIDO: falha ao iniciar faixa\n")


def main(argv):
    try:
        if argv[:1] == ["--worker"]:
            return worker(argv[1:])
        if argv:
            raise ValueError("uso: python -B testes/rodar_paralelo.py")
        plano = plan(list(leaves(load())))
        with ThreadPoolExecutor(max_workers=2) as pool:
            processos = list(pool.map(launch, (mods for mods, _ in plano)))
        for p in processos:
            print(p.stderr, file=sys.stderr, end="")
            print("\n".join(s for s in p.stdout.splitlines() if not s.startswith(MARK)), file=sys.stderr)
        recibos = [check(ids, p) for (_, ids), p in zip(plano, processos)]
        ids = sorted(t for d in recibos for t in d["started"])
        rc = int(any(p.returncode for p in processos))
        print(json.dumps(dict(status="FALHOU" if rc else "PASSOU", executados=len(ids),
            ids_sha256=hashlib.sha256(json.dumps(ids).encode()).hexdigest(),
            skips=[s for d in recibos for s in d["skips"]], expected=[t for d in recibos for t in d["expected"]],
            fail=sum(d["fail"] for d in recibos), error=sum(d["error"] for d in recibos),
            unexpected=sum(d["unexpected"] for d in recibos)), ensure_ascii=True))
        return rc
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        print(f"NAO_MEDIDO: {exc}; use a suite serial", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
