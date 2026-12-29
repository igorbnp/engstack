"""Ensaio independente, sintético e pequeno; não é motor de loops."""
import csv
import decimal
import io
import unittest

DATA = "area,massa\n1,10\n3,90\n1,\n"
D = decimal.Decimal
TARGET = D("25")


def calcular(text, method):
    rows = list(csv.DictReader(io.StringIO(text)))
    observed = [row for row in rows if row["massa"]]
    if method == "media":
        value = sum(D(row["massa"])/D(row["area"]) for row in observed) / len(observed)
    elif method == "ponderada":
        value = sum(D(row["massa"]) for row in observed) / sum(D(row["area"]) for row in observed)
    else:
        # Mutante: trata ausência como zero no denominador.
        value = sum(D(row["massa"] or "0") for row in rows) / sum(D(row["area"]) for row in rows)
    return value, len(observed), sum(D(row["area"]) for row in observed)


def decisao(base, novo, *, alvo, delta, guardrail):
    # Valores brutos; não confundir melhor score com liberdade de mudar semântica.
    if guardrail is None:
        return "INCONCLUSIVO"
    if not guardrail:
        return "REJEITAR"
    ganho = abs(base - alvo) - abs(novo - alvo)
    return "ELEGIVEL" if (ganho > 0 and ganho >= delta) else "INCONCLUSIVO"


class Prova(unittest.TestCase):
    def test_semantica_na_mesma_entrada(self):
        a=calcular(DATA,"media"); b=calcular(DATA,"ponderada")
        self.assertEqual((a[0],b[0]),(D("20"),TARGET))
        self.assertEqual(a[1:],b[1:])
        self.assertEqual(decisao(a[0],b[0],alvo=TARGET,delta=D("1"),guardrail=True),"ELEGIVEL")

    def test_mutante_ausencia(self):
        b=calcular(DATA,"ponderada"); m=calcular(DATA,"mutante")
        self.assertNotEqual(m[0],TARGET)
        self.assertEqual(decisao(b[0],m[0],alvo=TARGET,delta=D("1"),guardrail=False),"REJEITAR")

    def test_ganho_aparente_sem_gate(self):
        self.assertEqual(decisao(D("20"),TARGET,alvo=TARGET,delta=D("1"),guardrail=False),"REJEITAR")
        self.assertEqual(decisao(D("20"),TARGET,alvo=TARGET,delta=D("1"),guardrail=None),"INCONCLUSIVO")

    def test_regressao_acumulada(self):
        inicial, campeao, candidato, tolerancia = 20, 22, 24, 2
        # Nova rodada melhora uma métrica primária, mas um guardrail de memória
        # não pode perder cumulativamente mais que o contrato original.
        self.assertLessEqual(candidato-campeao, tolerancia)
        self.assertGreater(candidato-inicial, tolerancia)
        valido = candidato-campeao <= tolerancia and candidato-inicial <= tolerancia
        self.assertEqual(decisao(D("23"),TARGET,alvo=TARGET,delta=D("1"),guardrail=valido),"REJEITAR")

    def test_delta_insuficiente(self):
        self.assertEqual(decisao(D("24.99"),TARGET,alvo=TARGET,delta=D("1"),guardrail=True),"INCONCLUSIVO")

    def test_empate_com_delta_zero_nao_e_elegivel(self):
        self.assertEqual(decisao(D("20"), D("20"), alvo=TARGET, delta=D("0"), guardrail=True), "INCONCLUSIVO")

if __name__ == "__main__":
    unittest.main(verbosity=2)
