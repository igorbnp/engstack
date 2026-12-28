"""Contraprovas locais; sem executar programa recebido de fora."""
import os
from pathlib import Path
import platform
import sys
import tempfile
import unittest
from unittest.mock import patch

from ferramentas.criacao.plataforma import estado
from ferramentas.qualidade.bancada_portabilidade import ensaiar


class Portabilidade(unittest.TestCase):
    def test_launcher_presente_nao_e_execucao(self):
        with tempfile.TemporaryDirectory() as temp:
            f = Path(temp) / "chromium"
            f.write_bytes(b"fixture que nao e um navegador")
            with patch.dict(os.environ, {}, clear=True), patch("shutil.which", return_value=None):
                rel = estado(chromium_bin=f)
            self.assertEqual(rel["descoberta_chromium"], "PASSOU")
            self.assertEqual(rel["status"], "NAO_MEDIDO")

    def test_pacote_exato_com_dado_em_outro_processo(self):
        rc, rel = ensaiar(sys.platform, platform.machine().lower())
        self.assertEqual((rc, rel["estado"]), (0, "PASSOU"))
        self.assertEqual(rel["python"], platform.python_version())
        self.assertEqual(rel["rede_bloqueada"], "NAO_MEDIDO")

    def test_empacotar_sem_recurso_nao_vira_passou(self):
        rc, rel = ensaiar(sys.platform, platform.machine().lower(), com_recurso=False)
        self.assertEqual((rc, rel["estado"], rel["etapa"]), (1, "FALHOU", "gravar"))

    def test_nao_emprestar_outra_plataforma(self):
        with patch("subprocess.run", side_effect=AssertionError("nao executar fora do alvo")):
            rc, rel = ensaiar("outro-so", platform.machine().lower())
            self.assertEqual((rc, rel["estado"]), (2, "NAO_MEDIDO"))
            self.assertEqual(ensaiar(sys.platform, "outra-arquitetura")[0], 2)
