"""Modulo opcional de audio stdlib: leitura/loudness WAV PCM e sintese procedural."""
from __future__ import annotations

import io
import math
import random
import re
import struct
import sys
import unicodedata
import wave
from array import array
from pathlib import Path
from typing import Any

TAXA_PADRAO = 44100
LIMIAR_SILENCIO_DB = -60.0
PICO_MAXIMO_DB = -1.0
SEM_SINAL = float("-inf")

BASE_NOTAS = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
TIMBRES = {"seno", "quadrada", "dente-de-serra", "triangulo", "ruido", "aditivo"}
ADSR_PADRAO = [0.01, 0.1, 0.7, 0.1]
PAUSAS = ("-", "pausa")


def _db(x: float) -> float:
    return 20.0 * math.log10(x) if x > 0 else SEM_SINAL


def _lufs(e: float) -> float:
    return -0.691 + 10.0 * math.log10(e) if e > 0 else SEM_SINAL


def _finito(valor: Any, rotulo: str) -> float:
    try:
        x = float(valor)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{rotulo}: numero invalido ({valor!r})") from exc
    if not math.isfinite(x):
        raise ValueError(f"{rotulo}: numero nao finito ({valor!r})")
    return x


def _sem_acento(s: str) -> str:
    n = unicodedata.normalize("NFD", str(s).strip().lower())
    return "".join(c for c in n if unicodedata.category(c) != "Mn")


def ler_wav_bytes(dados: bytes) -> tuple[list[list[float]], int, int]:
    """Decodifica WAV PCM (8, 16, 24 ou 32 bits) em memoria."""
    try:
        with wave.open(io.BytesIO(dados), "rb") as w:
            n_canais = w.getnchannels()
            larg = w.getsampwidth()
            taxa = w.getframerate()
            n = w.getnframes()
            bruto = w.readframes(n)
    except (wave.Error, EOFError, struct.error) as exc:
        raise ValueError(f"nao e um WAV PCM legivel: {exc}") from exc
    if taxa <= 0 or n_canais <= 0:
        raise ValueError(f"cabecalho WAV invalido: taxa={taxa}, canais={n_canais}")
    total = n * n_canais
    if len(bruto) < total * larg:
        raise ValueError("WAV truncado")
    if larg == 1:
        v = [(b - 128) / 128.0 for b in bruto[:total]]
    elif larg == 2:
        v = [x / 32768.0 for x in struct.unpack(f"<{total}h", bruto[: total * 2])]
    elif larg == 3:
        v = [int.from_bytes(bruto[i * 3 : i * 3 + 3], "little", signed=True) / 8388608.0 for i in range(total)]
    elif larg == 4:
        v = [x / 2147483648.0 for x in struct.unpack(f"<{total}i", bruto[: total * 4])]
    else:
        raise ValueError(f"largura de amostra nao suportada: {larg} bytes")
    return [v[c::n_canais] for c in range(n_canais)], taxa, larg * 8


def ler_wav(caminho: Path | str) -> tuple[list[list[float]], int, int]:
    return ler_wav_bytes(Path(caminho).read_bytes())


def _coeficientes_k(taxa: int) -> list[tuple[list[float], list[float]]]:
    k = math.tan(math.pi * 1681.9744509555319 / taxa)
    q = 0.7071752369554196
    vh = 10 ** (3.999843853973347 / 20.0)
    vb = vh ** 0.4996667741545416
    a0 = 1 + k / q + k * k
    prat = (
        [(vh + vb * k / q + k * k) / a0, 2 * (k * k - vh) / a0, (vh - vb * k / q + k * k) / a0],
        [2 * (k * k - 1) / a0, (1 - k / q + k * k) / a0],
    )
    k = math.tan(math.pi * 38.13547087613982 / taxa)
    q = 0.5003270373253953
    a0 = 1 + k / q + k * k
    alta = ([1.0, -2.0, 1.0], [2 * (k * k - 1) / a0, (1 - k / q + k * k) / a0])
    return [prat, alta]


def _ponderar_k(x: list[float], taxa: int) -> list[float]:
    for (b0, b1, b2), (a1, a2) in _coeficientes_k(taxa):
        z1 = z2 = 0.0
        saida = [0.0] * len(x)
        for i, v in enumerate(x):
            y = b0 * v + z1
            z1 = b1 * v - a1 * y + z2
            z2 = b2 * v - a2 * y
            saida[i] = y
        x = saida
    return x


def loudness_aproximada(canais: list[list[float]], taxa: int) -> float:
    """LUFS aproximado (ponderacao K ITU-R BS.1770 + portao -70/-10 LU)."""
    if not canais or not canais[0]:
        return SEM_SINAL
    acumulados = []
    for c in canais:
        acum = [0.0]
        for v in _ponderar_k(c, taxa):
            acum.append(acum[-1] + v * v)
        acumulados.append(acum)
    n = len(canais[0])
    bloco, passo = int(0.4 * taxa), int(0.1 * taxa)
    if n < bloco:
        energias = [sum(a[n] for a in acumulados) / max(n, 1)]
    else:
        energias = [
            sum(a[i + bloco] - a[i] for a in acumulados) / bloco
            for i in range(0, n - bloco + 1, max(1, passo))
        ]
    ativos = [e for e in energias if _lufs(e) > -70.0]
    if not ativos:
        return SEM_SINAL
    relativo = _lufs(sum(ativos) / len(ativos)) - 10.0
    finais = [e for e in ativos if _lufs(e) > relativo]
    return _lufs(sum(finais) / len(finais))


def medir(canais: list[list[float]], taxa: int, bits: int = 16) -> dict[str, Any]:
    """Mede duracao, pico, RMS, crista, clipe, silencio e loudness aproximada."""
    n = len(canais[0]) if canais else 0
    if n == 0:
        return {
            "segundos": 0.0,
            "pico_db": SEM_SINAL,
            "rms_db": SEM_SINAL,
            "crista_db": 0.0,
            "clipe": 0,
            "silencio_inicio": 0.0,
            "silencio_fim": 0.0,
            "loudness": SEM_SINAL,
            "canais": len(canais),
            "ok_tecnico": False,
        }
    pico = max(max(abs(x) for x in c) for c in canais)
    rms = math.sqrt(sum(sum(x * x for x in c) for c in canais) / (n * len(canais)))
    teto = 1.0 - 1.0 / (2 ** (bits - 1))
    clipe = sum(1 for c in canais for x in c if abs(x) >= teto or x <= -1.0)
    lim = 10 ** (LIMIAR_SILENCIO_DB / 20.0)
    ativo = [i for i in range(n) if any(abs(c[i]) > lim for c in canais)]
    ini = ativo[0] / taxa if ativo else n / taxa
    fim = (n - 1 - ativo[-1]) / taxa if ativo else n / taxa
    pico_db = _db(pico)
    rms_db = _db(rms)
    ok = pico_db != SEM_SINAL and clipe == 0 and pico_db <= PICO_MAXIMO_DB
    return {
        "segundos": n / taxa,
        "pico_db": pico_db,
        "rms_db": rms_db,
        "crista_db": (pico_db - rms_db) if rms > 0 else 0.0,
        "clipe": clipe,
        "silencio_inicio": ini,
        "silencio_fim": fim,
        "loudness": loudness_aproximada(canais, taxa),
        "canais": len(canais),
        "ok_tecnico": ok,
    }


def freq_nota(nome: str) -> float:
    m = re.fullmatch(r"([A-Ga-g])([#b]?)(-?\d)", nome.strip())
    if not m:
        raise ValueError(f"nome de nota invalido: '{nome}' (use C4, F#3, Bb2)")
    midi = 12 * (int(m.group(3)) + 1) + BASE_NOTAS[m.group(1).upper()] + {"#": 1, "b": -1, "": 0}[m.group(2)]
    return 440.0 * (2.0 ** ((midi - 69) / 12.0))


def validar_partitura(p: dict[str, Any]) -> None:
    if not isinstance(p, dict) or not isinstance(p.get("faixas"), list) or not p["faixas"]:
        raise ValueError("partitura sem 'faixas'")
    if not 20 <= _finito(p.get("andamento", 0), "andamento") <= 300:
        raise ValueError("andamento fora de 20..300 bpm")
    if p.get("duracao") is not None and not 0 < _finito(p["duracao"], "duracao") <= 600:
        raise ValueError("duracao fora de 0..600 s")
    for campo in ("fade_entrada", "fade_saida"):
        if not 0 <= _finito(p.get(campo, 0), campo) <= 60:
            raise ValueError(f"{campo} fora de 0..60 s")
    if not 0 <= _finito(p.get("volume", 1.0), "volume") <= 4:
        raise ValueError("volume fora de 0..4")
    for i, f in enumerate(p["faixas"]):
        rot = f"faixa {i + 1}"
        timbre = _sem_acento(f.get("timbre", ""))
        if timbre not in TIMBRES:
            raise ValueError(f"{rot}: timbre '{f.get('timbre')}' desconhecido")
        if not 1 <= int(f.get("repetir", 1)) <= 1000:
            raise ValueError(f"{rot}: repetir fora de 1..1000")
        if not 0 <= _finito(f.get("volume", 0.5), f"{rot} volume") <= 4:
            raise ValueError(f"{rot}: volume fora de 0..4")
        _finito(f.get("pan", 0.0), f"{rot} pan")
        adsr = [_finito(x, f"{rot} adsr") for x in f.get("adsr", ADSR_PADRAO)]
        if len(adsr) != 4 or min(adsr) < 0 or max(adsr[0], adsr[1], adsr[3]) > 60 or not 0 <= adsr[2] <= 1:
            raise ValueError(f"{rot}: adsr invalido")
        if timbre == "aditivo" and not f.get("parciais"):
            raise ValueError(f"{rot}: timbre aditivo requer 'parciais'")
        if not f.get("notas"):
            raise ValueError(f"{rot}: sem notas")
        for n in f["notas"]:
            if not isinstance(n, list) or len(n) != 2 or not 0 < _finito(n[1], f"{rot} duracao") <= 600:
                raise ValueError(f"{rot}: nota invalida {n!r}")
            if str(n[0]).strip() not in PAUSAS:
                for parte in str(n[0]).split("+"):
                    freq_nota(parte)


def oscilador(timbre: str, fase: float, parciais: list[float] | None = None) -> float:
    if timbre == "seno":
        return math.sin(2.0 * math.pi * fase)
    if timbre == "quadrada":
        return 1.0 if fase < 0.5 else -1.0
    if timbre == "dente-de-serra":
        return 2.0 * fase - 1.0
    if timbre == "triangulo":
        return 4.0 * abs(fase - 0.5) - 1.0
    return sum(a * math.sin(2.0 * math.pi * fase * (k + 1)) for k, a in enumerate(parciais or []))


def renderizar_nota(
    freq: float,
    timbre: str,
    dur: float,
    adsr: list[float],
    parciais: list[float] | None,
    rng: random.Random,
    *,
    taxa: int = TAXA_PADRAO,
) -> list[float]:
    a, d, s, r = adsr
    n_corpo = int(round(dur * taxa))
    n_total = n_corpo + int(round(r * taxa))
    norma = (sum(abs(x) for x in (parciais or [])) if timbre == "aditivo" else 1.0) or 1.0
    saida = [0.0] * n_total
    fase = 0.0
    passo = freq / taxa
    alfa = 1.0 - math.exp(-2.0 * math.pi * min(freq, taxa / 2.1) / taxa)
    filtro = 0.0
    nivel_fim = 0.0
    for i in range(n_total):
        t = i / taxa
        if i < n_corpo:
            if a > 0 and t < a:
                env = t / a
            elif d > 0 and t < a + d:
                env = 1.0 - (1.0 - s) * (t - a) / d
            else:
                env = s
            nivel_fim = env
        else:
            tr = (i - n_corpo) / taxa
            env = nivel_fim * max(0.0, 1.0 - tr / r) if r > 0 else 0.0
        if timbre == "ruido":
            filtro += alfa * (rng.uniform(-1.0, 1.0) - filtro)
            amostra = filtro
        else:
            amostra = oscilador(timbre, fase, parciais) / norma
            fase += passo
            fase -= int(fase)
        saida[i] = amostra * env
    return saida


def renderizar(p: dict[str, Any], *, taxa: int = TAXA_PADRAO) -> tuple[list[list[float]], dict[str, Any]]:
    validar_partitura(p)
    batida = 60.0 / float(p["andamento"])
    estereo = bool(p.get("estereo", False))
    n_canais = 2 if estereo else 1
    semente = int(p.get("semente", 1))
    eventos = []
    fim_pausas = 0
    for i, f in enumerate(p["faixas"]):
        timbre = _sem_acento(f["timbre"])
        adsr = [float(x) for x in f.get("adsr", ADSR_PADRAO)]
        vol = float(f.get("volume", 0.5))
        pan = max(-1.0, min(1.0, float(f.get("pan", 0.0))))
        ang = (pan + 1.0) * math.pi / 4.0
        gl, gr = (math.cos(ang), math.sin(ang)) if estereo else (1.0, 1.0)
        rng = random.Random(semente * 1000 + i)
        t_batidas = 0.0
        for _ in range(int(f.get("repetir", 1))):
            for nome, dur in f["notas"]:
                dur_s = float(dur) * batida
                if str(nome).strip() not in PAUSAS:
                    partes = str(nome).split("+")
                    for parte in partes:
                        am = renderizar_nota(freq_nota(parte), timbre, dur_s, adsr, f.get("parciais"), rng, taxa=taxa)
                        g = vol / (len(partes) ** 0.5)
                        eventos.append((int(round(t_batidas * batida * taxa)), am, g * gl, g * gr))
                t_batidas += float(dur)
        fim_pausas = max(fim_pausas, int(round(t_batidas * batida * taxa)))

    fim = max([ini + len(am) for ini, am, _, _ in eventos] + [fim_pausas])
    total = int(round(float(p["duracao"]) * taxa)) if p.get("duracao") else fim
    if total < 1:
        raise ValueError("partitura gerou 0 amostras")
    canais = [[0.0] * total for _ in range(n_canais)]
    for ini, am, gl, gr in eventos:
        for c, g in enumerate((gl, gr)[:n_canais]):
            dest = canais[c]
            for k, x in enumerate(am):
                if ini + k >= total:
                    break
                dest[ini + k] += x * g

    mestre = float(p.get("volume", 1.0))
    fi = int(float(p.get("fade_entrada", 0)) * taxa)
    fo = int(float(p.get("fade_saida", 0)) * taxa)
    acima = 0
    for dest in canais:
        for k in range(total):
            x = dest[k] * mestre
            if k < fi:
                x *= k / fi
            if fo and k >= total - fo:
                x *= (total - 1 - k) / fo
            if abs(x) > 1.0:
                acima += 1
                x = max(-1.0, min(1.0, x))
            dest[k] = x
    return canais, {
        "amostras": total,
        "segundos": total / taxa,
        "canais": n_canais,
        "taxa": taxa,
        "acima_de_0dBFS": acima,
    }


def wav_bytes(canais: list[list[float]], *, taxa: int = TAXA_PADRAO) -> bytes:
    if not canais or not canais[0]:
        raise ValueError("nao se grava WAV com 0 amostras")
    n = len(canais[0])
    n_canais = len(canais)
    dados = array("h", [0] * (n * n_canais))
    for c, dest in enumerate(canais):
        for k, x in enumerate(dest):
            clamped = max(-1.0, min(1.0, x))
            dados[k * n_canais + c] = int(round(clamped * 32767))
    if sys.byteorder == "big":
        dados.byteswap()
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(n_canais)
        w.setsampwidth(2)
        w.setframerate(taxa)
        w.writeframes(dados.tobytes())
    return buf.getvalue()


def escrever_wav(caminho: Path | str, canais: list[list[float]], *, taxa: int = TAXA_PADRAO) -> Path:
    alvo = Path(caminho)
    alvo.parent.mkdir(parents=True, exist_ok=True)
    alvo.write_bytes(wav_bytes(canais, taxa=taxa))
    return alvo
