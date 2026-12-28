"""Controle independente de portabilidade. Exercita SOMENTE a fixture embutida."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZipFile, ZipInfo


REGRA = "ação: maré".encode("utf-8")
# Programa próprio de teste: o recurso precisa estar no ZIP, não na árvore fonte.
PROGRAMA = b'''import json, locale, platform, struct, sys, time, zipfile
from pathlib import Path
with zipfile.ZipFile(sys.argv[0]) as z:
    texto = z.read("regra.txt").decode("utf-8")
estado = Path(sys.argv[2])
if sys.argv[1] == "gravar":
    with estado.open("x", encoding="utf-8") as f: f.write(texto)
print(json.dumps({"valor": estado.read_text(encoding="utf-8"), "so": sys.platform,
                  "arch": platform.machine().lower(), "python": platform.python_version(),
                  "fs": sys.getfilesystemencoding(), "locale": locale.setlocale(locale.LC_CTYPE),
                  "bits": struct.calcsize("P") * 8, "zona": time.tzname[0]}))
'''


def construir(destino: Path, *, com_recurso: bool = True) -> None:
    with ZipFile(destino, "x") as z:
        partes = [("__main__.py", PROGRAMA)]
        if com_recurso:
            partes.append(("regra.txt", REGRA))
        for nome, dados in partes:
            info = ZipInfo(nome, (2020, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o644 << 16
            z.writestr(info, dados)


def _ensaiar(so: str, arch: str, *, com_recurso: bool) -> tuple[int, dict]:
    host = (sys.platform, platform.machine().lower())
    if (so, arch) != host:
        return 2, {"estado": "NAO_MEDIDO", "motivo": "alvo diferente do executor",
                   "alvo": [so, arch], "executor": list(host)}
    with tempfile.TemporaryDirectory(prefix="engstack-port-") as tmp:
        base = Path(tmp)
        pacote = base / "construido.pyz"
        construir(pacote, com_recurso=com_recurso)
        sha = hashlib.sha256(pacote.read_bytes()).hexdigest()
        entrega = base / "Aplicação portátil"
        entrega.mkdir()
        copia = entrega / "estudo.pyz"
        shutil.copyfile(pacote, copia)
        pacote.unlink()  # somente nosso temporário; nenhuma origem restante
        info = {"amostra": "fixture-zipapp", "alvo": list(host), "sha256": sha,
                "rede_bloqueada": "NAO_MEDIDO", "instalador_nativo": "NAO_MEDIDO"}
        if hashlib.sha256(copia.read_bytes()).hexdigest() != sha:
            return 1, {**info, "estado": "FALHOU", "etapa": "copia"}
        perfil = base / "Perfil de São"
        perfil.mkdir()
        env = {k: os.environ[k] for k in ("SystemRoot", "WINDIR", "TZ", "LANG", "LC_ALL")
               if k in os.environ}
        env.update(HOME=str(perfil), USERPROFILE=str(perfil), TMPDIR=str(perfil),
                   TEMP=str(perfil), TMP=str(perfil), PATH=os.defpath)
        estado = perfil / "lição.txt"
        for etapa in ("gravar", "reabrir"):
            pasta = base / etapa
            pasta.mkdir()
            try:
                proc = subprocess.run(
                    [sys.executable, "-I", "-B", str(copia), etapa, str(estado)],
                    cwd=pasta, env=env, capture_output=True, timeout=8, check=False,
                )
                r = json.loads(proc.stdout) if proc.returncode == 0 else {}
                if (not isinstance(r, dict) or (r.get("so"), r.get("arch")) != host
                        or r.get("valor") != REGRA.decode("utf-8")
                        or estado.read_bytes() != REGRA):
                    return 1, {**info, "estado": "FALHOU", "etapa": etapa, "rc": proc.returncode}
            except (OSError, ValueError, subprocess.TimeoutExpired):
                return 1, {**info, "estado": "FALHOU", "etapa": etapa}
        return 0, {**info, "estado": "PASSOU", "etapa": "efeito_e_reabertura_fria",
                   "python": r["python"], "fs": r["fs"], "locale": r["locale"],
                   "bits_processo": r["bits"], "zona": r["zona"]}


def ensaiar(so: str, arch: str, *, com_recurso: bool = True) -> tuple[int, dict]:
    """Só cria temporários próprios; não aceita pacote, comando ou caminho externo."""
    try:
        return _ensaiar(so, arch, com_recurso=com_recurso)
    except (OSError, ValueError) as exc:
        return 1, {"estado": "FALHOU", "etapa": "preparar_ou_finalizar",
                   "classe_erro": type(exc).__name__}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--so", required=True, help="ex.: linux, win32 (sys.platform)")
    p.add_argument("--arch", required=True, help="platform.machine() em minúsculas")
    args = p.parse_args()
    rc, rel = ensaiar(args.so, args.arch)
    print(json.dumps(rel, sort_keys=True))
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
