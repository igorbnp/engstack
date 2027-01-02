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


def registrar(arquivo, evento, limite, guardar_fonte=False):
    """Janela de consulta e fonte de autorização têm vidas diferentes."""
    estado = ler(arquivo)
    estado["seq"] += 1
    evento = dict(evento, id=estado["seq"])
    estado["recentes"] = (estado["recentes"] + [evento])[-limite:]
    if guardar_fonte:
        estado["fontes"][str(evento["id"])] = evento
    gravar(arquivo, estado)
    return evento["id"]


def concluir(arquivo, apenas_janela=False, aceitar_ausencia=False):
    estado = ler(arquivo)
    pedido = estado["pedido"]
    if pedido["concluido"]:
        return "repetição"
    if apenas_janela:  # Mutante: a fonte some quando a exibição roda.
        fonte = next((e for e in estado["recentes"] if e["id"] == pedido["fonte"]), None)
    else:
        fonte = estado["fontes"].get(str(pedido["fonte"]))
    esperado = {"id": pedido["fonte"], "tipo": "autorização",
                "pedido": "A", "autor": "recebedor", "dia": 1, "quantidade": 3}
    if fonte != esperado and not (aceitar_ausencia and fonte is None):
        return "fonte inválida"
    pedido["concluido"] = True
    estado["entregas"] += 1
    gravar(arquivo, estado)
    return "concluída"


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

    def preparar_referencia(self):
        gravar(self.arquivo, {"seq": 0, "recentes": [], "fontes": {},
                             "pedido": {"fonte": None, "concluido": False}, "entregas": 0})
        fonte = registrar(self.arquivo, {"tipo": "autorização", "pedido": "A",
                                          "autor": "recebedor", "dia": 1, "quantidade": 3},
                           2, guardar_fonte=True)
        estado = ler(self.arquivo)
        estado["pedido"]["fonte"] = fonte
        gravar(self.arquivo, estado)
        registrar(self.arquivo, {"tipo": "consulta", "dia": 2}, 2)
        self.assertEqual([e["id"] for e in ler(self.arquivo)["recentes"]], [1, 2])
        registrar(self.arquivo, {"tipo": "consulta", "dia": 3}, 2)
        depois = ler(self.arquivo)
        self.assertEqual([e["id"] for e in depois["recentes"]], [2, 3])
        self.assertEqual(depois["fontes"]["1"]["pedido"], "A")
        return depois

    def conferir_fonte_retirada_da_janela(self, apenas_janela):
        self.preparar_referencia()
        self.assertEqual(concluir(self.arquivo, apenas_janela), "concluída",
                         "fonte durável bloqueada após sair da janela")
        self.assertEqual(ler(self.arquivo)["entregas"], 1)
        self.assertEqual(concluir(self.arquivo, apenas_janela), "repetição")
        self.assertEqual(ler(self.arquivo)["entregas"], 1)

    def conferir_fonte_ausente(self, aceitar_ausencia):
        estado = self.preparar_referencia()
        for campo, valor in [(None, None), ("id", 2), ("autor", "outro"),
                            ("pedido", "B"), ("dia", 2), ("quantidade", 4)]:
            mutado = json.loads(json.dumps(estado))
            if campo is None:
                del mutado["fontes"]["1"]
            else:
                mutado["fontes"]["1"][campo] = valor
            gravar(self.arquivo, mutado)
            self.assertEqual(concluir(self.arquivo, aceitar_ausencia=aceitar_ausencia),
                             "fonte inválida", "fonte ausente ou errada autorizou efeito")
            self.assertEqual(ler(self.arquivo), mutado)

    def test_referencia_duravel_apos_evicao(self):
        self.conferir_fonte_retirada_da_janela(self.defeituoso)

    def test_referencia_ausente_ou_errada_falha_fechada(self):
        self.conferir_fonte_ausente(False)

    def test_oraculo_detecta_janela_como_autoridade(self):
        with self.assertRaisesRegex(AssertionError, "fonte durável bloqueada"):
            self.conferir_fonte_retirada_da_janela(True)

    def test_oraculo_detecta_aceite_sem_fonte(self):
        with self.assertRaisesRegex(AssertionError, "fonte ausente ou errada autorizou efeito"):
            self.conferir_fonte_ausente(True)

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
