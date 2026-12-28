"""Integridade documental do repertório, independente de navegador ou rede.

Não é avaliação estética; testes de uso e o piloto estão no próprio laboratório.
"""
from pathlib import Path
import hashlib
import ast
import json
import re
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
ATLAS = ROOT / 'skills' / 'criar' / 'repertorio'


def verificar_manifesto(pasta: Path, manifesto: str) -> list[str]:
    """Detecta ausência, divergência de bytes, entrada repetida e caminho fora da pasta."""
    vistos = set()
    erros = []
    for linha in (pasta / manifesto).read_text(encoding='utf-8').splitlines():
        m = re.fullmatch(r'([0-9a-f]{64})  (?:\./)?([^\\]+)', linha)
        if not m:
            erros.append('entrada inválida')
            continue
        digest, relativo = m.groups()
        p = Path(relativo)
        alvo = pasta / p
        if (p.is_absolute() or any(part in ('..', '.') for part in p.parts)
                or ':' in relativo or p == Path(manifesto) or p in vistos
                or not alvo.resolve().is_relative_to(pasta.resolve()) or alvo.is_symlink()):
            erros.append(f'caminho inválido: {relativo}')
            continue
        vistos.add(p)
        if not alvo.is_file() or hashlib.sha256(alvo.read_bytes()).hexdigest() != digest:
            erros.append(f'evidência ausente ou alterada: {relativo}')
    if not vistos:
        erros.append('manifesto sem evidências')
    reais = {p.relative_to(pasta) for p in pasta.rglob('*')
             if (p.is_file() or p.is_symlink()) and p.relative_to(pasta) != Path(manifesto)
             and '__pycache__' not in p.relative_to(pasta).parts and p.suffix != '.pyc'}
    if reais - vistos:
        erros.append('arquivos omitidos no manifesto: '+', '.join(sorted(map(str, reais-vistos))))
    return erros


class RepertorioVisualTest(unittest.TestCase):
    def test_indice_e_referencias_atlas(self):
        indice = (ATLAS / 'README.md').read_text(encoding='utf-8')
        principal = (ROOT / 'skills' / 'criar' / 'SKILL.md').read_text(encoding='utf-8')
        self.assertIn('(repertorio/README.md)', principal)
        links = re.findall(r'\]\(([^)]+)\)', indice)
        self.assertGreaterEqual(len(links), 5)
        for link in links:
            if '://' not in link and not link.startswith('#'):
                self.assertTrue((ATLAS / link).is_file(), f'link local quebrado: {link}')
        atlas = (ATLAS / 'atlas.md').read_text(encoding='utf-8')
        evidencias = (ATLAS / 'evidence.md').read_text(encoding='utf-8')
        familias = re.findall(r'^### F(\d+)\.', atlas, re.M)
        refs = re.findall(r'^## E(\d+)\s', evidencias, re.M)
        referencias_usadas = set(re.findall(r'\[E(\d+)\]', atlas))
        self.assertGreaterEqual(len(familias), 12)
        self.assertEqual(len(familias), len(set(familias)))
        self.assertEqual(len(refs), len(set(refs)))
        self.assertEqual(referencias_usadas, set(refs))

    def test_capturas_e_fontes_versionadas(self):
        for pasta, nome in [('tecnicas', 'SHA256SUMS'), ('laboratorio', 'MANIFEST.sha256'), ('benchmark/ensaio-exploratorio', 'MANIFEST.sha256')]:
            with self.subTest(pasta=pasta):
                self.assertEqual(verificar_manifesto(ATLAS / pasta, nome), [])

    def test_contraprova_hash_reprova_alteracao(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p / 'captura.png').write_bytes(b'fixture')
            manifesto = p / 'manifesto'
            linha = f"{hashlib.sha256(b'fixture').hexdigest()}  ./captura.png\n"
            manifesto.write_text(linha, encoding='utf-8')
            self.assertEqual(verificar_manifesto(p, 'manifesto'), [])
            (p / 'omitido.png').write_bytes(b'outro recurso')
            self.assertTrue(any('omitidos' in e for e in verificar_manifesto(p, 'manifesto')))
            (p / 'omitido.png').unlink()
            (p / 'captura.png').write_bytes(b'alterado')
            self.assertIn('evidência ausente ou alterada: captura.png', verificar_manifesto(p, 'manifesto'))
            manifesto.write_text(linha + linha.replace('./captura.png', '../externo.png'), encoding='utf-8')
            self.assertTrue(any('caminho inválido' in erro for erro in verificar_manifesto(p, 'manifesto')))

    def test_sintaxe_padrão_python_311(self):
        for p in ATLAS.rglob('*.py'):
            with self.subTest(arquivo=str(p.relative_to(ATLAS))):
                ast.parse(p.read_text(encoding='utf-8'), filename=str(p.relative_to(ATLAS)), feature_version=(3, 11))

    def test_piloto_arquivado_declara_limite(self):
        resumo = json.loads((ATLAS / 'benchmark' / 'pilot-delivery' / 'summary.json').read_text(encoding='utf-8'))
        self.assertEqual(resumo['scope'], 'MECHANISM_ONLY')
        self.assertEqual(resumo['efficacy'], 'NAO_MEDIDO')
        self.assertEqual(resumo['approval'], 'NOT_AUTOMATED')
        self.assertNotIn('winner', resumo)
        self.assertEqual(resumo['dimensions']['usabilidade'], {'NAO_MEDIDO': 2})


if __name__ == '__main__':
    unittest.main()
