"""Ensaio descartável da paridade por contrato no leitor Caderno sintético.

Requer checkout local da bancada E no ref registrado. Sem rede nem alteração
na fonte; a saída é evidência reduzida, não aprovação de sistema ou agente.
"""
from __future__ import annotations

import argparse
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

REF = "3af6f7ecd7c7643e7bec55cf0ed051d5040a0413"
ORIGINAL = '''        return tuple(n for n in self.notes if (not favorites_only or n.name in self.favorites)
                     and all(w in fold(n.name + " " + n.title + " " + n.body) for w in words))'''
REFATORADO = '''        def matches(note: Note) -> bool:
            if not words:
                return True
            haystack = fold(note.name + " " + note.title + " " + note.body)
            return all(w in haystack for w in words)

        return tuple(n for n in self.notes
                     if (not favorites_only or n.name in self.favorites) and matches(n))'''


def run(args: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=20)


def unpack(repo: Path, dest: Path):
    p = subprocess.run(["git", "-C", str(repo), "archive", "--format=tar", REF],
                       capture_output=True, check=True, timeout=10)
    dest.mkdir()
    with tarfile.open(fileobj=io.BytesIO(p.stdout)) as archive:
        # Extrai apenas diretórios/arquivos regulares do fixture local fixado.
        for item in archive.getmembers():
            path = dest / item.name
            path.resolve().relative_to(dest.resolve())
            if item.isdir():
                path.mkdir(parents=True, exist_ok=True)
            elif item.isfile():
                path.parent.mkdir(parents=True, exist_ok=True)
                source = archive.extractfile(item)
                if source is None:
                    raise RuntimeError("arquivo ausente no fixture")
                path.write_bytes(source.read())
                path.chmod(item.mode & 0o755)
            else:
                raise RuntimeError("entrada não regular no fixture")


def behavior(app: Path, folder: Path, state_dir: Path):
    state_dir.mkdir()
    state = state_dir / "estado.json"
    traces = {}
    def invoke(label, *args, expected=0, collection=True, state_path=state):
        cmd = [sys.executable, "-B", "-m", "leitor", "--headless", "--state", str(state_path)]
        if collection:
            cmd += ["--collection", str(folder)]
        p = run([*cmd, *args], app)
        if p.returncode != expected:
            raise RuntimeError(f"{label}: rc inesperado {p.returncode} (esperado {expected})")
        value = json.loads(p.stdout) if expected == 0 else None
        traces[label] = {"rc": p.returncode, "saida": value}
        return value
    invoke("consulta_vazia")
    assert not state.exists()
    conjunctive = invoke("busca_conjuntiva", "--search", "mapa bussola")
    invoke("busca_acentos", "--search", "AGUA")
    invoke("busca_sem_resultado", "--search", "nebulosa")
    opened = invoke("abrir", "--open", "01.md")
    assert opened["current"] == "01.md"
    invoke("favoritar", "--toggle-favorite", "01.md")
    restored = invoke("restart_favoritos", "--favorites", collection=False)
    assert [n["name"] for n in restored["notes"]] == ["01.md"]
    before = state.read_bytes()
    invoke("nota_ausente", "--open", "ausente.md", expected=1)
    assert state.read_bytes() == before
    broken = state_dir / "quebrado.json"
    broken.write_bytes(b'{"version":99}')
    invoke("estado_invalido", expected=2, state_path=broken)
    assert broken.read_bytes() == b'{"version":99}'
    invoke("desfavoritar", "--toggle-favorite", "01.md")
    final = invoke("restart_sem_favorito", "--favorites", collection=False)
    assert final["notes"] == [] and final["current"] == "01.md"
    return traces, json.loads(state.read_text()), [n["name"] for n in conjunctive["notes"]]


def gravar_resultado(destino: Path, resultado: dict):
    # Evidências são registros distintos; não substituir rodada anterior.
    payload = json.dumps(resultado, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    with destino.open("x", encoding="utf-8") as arquivo:
        arquivo.write(payload)


def main():
    if not __debug__:
        raise SystemExit("Execute sem -O; o ensaio usa asserções como oráculo.")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--caderno", required=True, type=Path)
    cli.add_argument("--saida", required=True, type=Path)
    opts = cli.parse_args()
    if opts.saida.exists() or opts.saida.is_symlink():
        cli.error("arquivo de saída já existe; escolha um arquivo novo. Evidência anterior preservada.")
    result = {"ref_fonte": REF, "escopo": "motor CLI sintético; interface gráfica NAO_MEDIDO"}
    with tempfile.TemporaryDirectory(prefix="paridade-caderno-") as tmp:
        root = Path(tmp)
        folder = root / "notas São João"
        folder.mkdir()
        fixtures = {
            "01.md": "# Água\nMapa e bússola.\n",
            "02.md": "# Luz\nMapa de sombra.\n",
            "03.txt": "Campo\nBússola fria.\n",
        }
        for name, data in fixtures.items():
            (folder / name).write_text(data, encoding="utf-8")
        snapshots = {}
        contracts = {}
        suite_rc = {}
        for version in ("baseline", "refatoracao", "mutante"):
            app = root / version
            unpack(opts.caderno.resolve(), app)
            model = app / "leitor" / "model.py"
            original = model.read_text(encoding="utf-8")
            assert original.count(ORIGINAL) == 1
            if version != "baseline":
                replacement = REFATORADO
                if version == "mutante":
                    replacement = replacement.replace("all(w in haystack", "any(w in haystack")
                model.write_text(original.replace(ORIGINAL, replacement), encoding="utf-8")
            p = run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests"], app)
            suite_rc[version] = p.returncode
            snapshots[version], state, found = behavior(app, folder, root / f"estado-{version}")
            contracts[version] = {"conjuntiva": found, "estado_final": state}
        expected = ["01.md"]  # "mapa" e "bússola", não uma das palavras.
        assert suite_rc == {"baseline": 0, "refatoracao": 0, "mutante": 0}
        for version in ("baseline", "refatoracao"):
            assert contracts[version]["conjuntiva"] == expected
        assert snapshots["baseline"] == snapshots["refatoracao"]
        assert contracts["baseline"]["estado_final"] == contracts["refatoracao"]["estado_final"]
        changed = [k for k in snapshots["baseline"] if snapshots["baseline"][k] != snapshots["mutante"][k]]
        assert changed == ["busca_conjuntiva"]
        assert contracts["mutante"]["conjuntiva"] != expected
        assert all((folder / name).read_text(encoding="utf-8") == data for name, data in fixtures.items())
        result.update({
            "suite_original_rc": suite_rc,
            "casos_contrato": list(snapshots["baseline"]),
            "oraculo_busca_conjuntiva": expected,
            "respostas_busca_conjuntiva": {v: c["conjuntiva"] for v, c in contracts.items()},
            "refatoracao_paridade": "PASSOU",
            "mutante_paridade": "FALHOU",
            "diferencas_mutante": changed,
            "estado_final_refatoracao_igual": True,
            "notas_intactas": True,
            "melhoria_desempenho": "NAO_MEDIDO",
        })
    try:
        gravar_resultado(opts.saida, result)
    except FileExistsError:
        cli.error("arquivo de saída já existe; escolha um arquivo novo. Evidência anterior preservada.")
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
