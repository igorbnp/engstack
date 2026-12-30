"""Ensaios neutros de transições duráveis; não certificam produtos consumidores."""
import json
from pathlib import Path
import sys
import tempfile
import unittest


def ler(arquivo):
    return json.loads(arquivo.read_text(encoding="utf-8"))


def gravar(arquivo, dados):
    arquivo.write_text(json.dumps(dados), encoding="utf-8")


def emitir(arquivo, regra, contagens, por_slot):
    """A oficina pode trocar a regra do mesmo slot entre edições do catálogo."""
    emitidos = ler(arquivo)
    qualifica = contagens.get(regra["pratica"], 0) >= regra["minimo"]
    if por_slot:  # Mutante: um certificado antigo passa a habilitar qualquer edição neste slot.
        qualifica |= any(cert["slot"] == regra["slot"] for cert in emitidos)
    if qualifica and not any(cert["edicao"] == regra["edicao"] for cert in emitidos):
        emitidos.append({"edicao": regra["edicao"], "slot": regra["slot"]})
        gravar(arquivo, emitidos)


def visitar(arquivo, reter, bloquear_no_teto):
    """A rota tem um total fixo de paradas; o histórico só serve para listar as últimas."""
    rota = ler(arquivo)
    if rota["feitas"] == rota["total"]:
        return "encerrada"
    if bloquear_no_teto and len(rota["recentes"]) == reter:
        return "bloqueada"
    rota["feitas"] += 1
    rota["recentes"] = (rota["recentes"] + [rota["feitas"]])[-reter:]
    gravar(arquivo, rota)
    return "concluída" if rota["feitas"] == rota["total"] else "avançou"


class Durabilidade(unittest.TestCase):
    defeituoso = False

    def setUp(self):
        temporario = tempfile.TemporaryDirectory()
        self.addCleanup(temporario.cleanup)
        self.arquivo = Path(temporario.name) / "estado.json"

    def conferir_edicoes(self, por_slot):
        a = dict(edicao="A", slot=7, pratica="desenho", minimo=1, titulo="Estudo")
        b = dict(edicao="B", slot=7, pratica="gravura", minimo=3, titulo="Prancha")
        historico_a = [{"edicao": "A", "slot": 7}]
        gravar(self.arquivo, [])
        emitir(self.arquivo, a, {"desenho": 1}, por_slot)
        self.assertEqual(ler(self.arquivo), historico_a)
        emitir(self.arquivo, dict(a, titulo="Estudo livre"), {"desenho": 1}, por_slot)
        self.assertEqual(ler(self.arquivo), historico_a, "rótulo não gera nova emissão")

        emitir(self.arquivo, b, {"desenho": 8, "gravura": 2}, por_slot)
        self.assertEqual(ler(self.arquivo), historico_a, "B liberada sem cumprir a nova regra")
        for _ in range(2):
            emitir(self.arquivo, b, {"gravura": 3}, por_slot)
        self.assertEqual(ler(self.arquivo), historico_a + [{"edicao": "B", "slot": 7}])

    def conferir_teto(self, bloquear_no_teto):
        gravar(self.arquivo, {"total": 4, "feitas": 0, "recentes": []})
        # Cada chamada lê o arquivo de novo. O esperado é a rota, não sucesso do write.
        passos = [
            ("avançou", 1, [1]), ("avançou", 2, [1, 2]),
            ("avançou", 3, [2, 3]), ("concluída", 4, [3, 4]),
            ("encerrada", 4, [3, 4]),
        ]
        for resultado, feitas, recentes in passos:
            atual = visitar(self.arquivo, 2, bloquear_no_teto)
            self.assertEqual(atual, resultado, f"próxima visita sem efeito: {feitas}")
            self.assertEqual(ler(self.arquivo), {"total": 4, "feitas": feitas, "recentes": recentes})

    def test_edicoes_validas(self):
        self.conferir_edicoes(self.defeituoso)

    def test_apos_teto_e_reabertura(self):
        self.conferir_teto(self.defeituoso)

    def test_oraculo_detecta_emissao_indevida(self):
        with self.assertRaisesRegex(AssertionError, "B liberada sem cumprir"):
            self.conferir_edicoes(True)

    def test_oraculo_detecta_primeira_visita_apos_teto(self):
        with self.assertRaisesRegex(AssertionError, "próxima visita sem efeito: 3"):
            self.conferir_teto(True)


if __name__ == "__main__":
    if "--controle-defeituoso" in sys.argv:
        sys.argv.remove("--controle-defeituoso")
        Durabilidade.defeituoso = True
    unittest.main()
