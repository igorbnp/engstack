"""Casos funcionais reais do CLI editorial: cercas Markdown e linhas originais."""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CASOS = json.loads((ROOT / 'testes/casos_prosa_cercas.json').read_text(encoding='utf-8'))


class ProsaCercas(unittest.TestCase):
    def test_codigo_numa_linha_so_nao_abre_cerca(self):
        from ferramentas.criacao.prosa import normalizar_md
        self.assertEqual("```a``` texto\nfica", normalizar_md("```a``` texto\nfica"))
        self.assertEqual("antes\ndepois", normalizar_md("antes\n```py\nx\n```\ndepois"))

    def test_anuncio_vazio_e_suspeita_leve_e_a_frase_direta_passa(self):
        from ferramentas.criacao.prosa import lint_prosa
        for frase in ("É importante destacar que a pasta ocupa espaço.", "Vale ressaltar que o prazo é sexta.",
                      "O painel tem papel crucial na rotina.", "Isso é, em sua essência, um acordo.",
                      "Cabe ressaltar que o prazo mudou.", "Venha mergulhar no universo dos vinhos.",
                      "A lei foi um divisor de águas."):
            self.assertEqual([a[1] for a in lint_prosa(frase)], ["fraco"], frase)
        for frase in ("A pasta ocupa 4 GB.", "Vale destacar o nome dele.", "O papel é fundamental para embrulhar.",
                      "No sábado vamos mergulhar no naufrágio.", "Vamos mergulhar em águas rasas na Bahia.",
                      "O divisor de águas entre as bacias fica ao norte."):
            self.assertEqual(lint_prosa(frase), [], frase)

    def test_cli_cercas_e_linhas(self):
        with tempfile.TemporaryDirectory() as tmp:
            for c in CASOS:
                with self.subTest(caso=c['id']):
                    arquivo = Path(tmp) / (c['id'] + '.md')
                    arquivo.write_text(c['md'], encoding='utf-8')
                    p = subprocess.run([sys.executable, '-B', '-m', 'ferramentas.criacao.prosa', 'lint', str(arquivo)],
                                       cwd=ROOT, capture_output=True, encoding='utf-8', timeout=5)
                    achados = [list(x) for x in re.findall(r':(\d+): \[forte\] nome generico: (\w+)', p.stdout)]
                    achados = [[int(linha), trecho] for linha, trecho in achados]
                    # Não basta comparar rc: posição e número de diagnósticos também importam.
                    self.assertEqual((p.returncode, achados), (c['rc'], c['achados']), p.stdout)
                    self.assertEqual(len(p.stdout.splitlines()), len(c['achados']), p.stdout)
