"""Reproduz o diagnóstico de estrutura tonal nas capturas arquivadas.

Prova de limitação, não classificador estético ou teste de UI renderizada.
"""
from __future__ import annotations
import hashlib
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3]))
from ferramentas.criacao.valor import analisar_bytes
from ferramentas.qualidade.ui_audit import contraste_wcag


def main() -> None:
    casos = [
        ('calmo.png', '31626eb2645c678d01d8dc71f1a3d286b4fecc4019917b40defa947a05980726', False, '#ffffff', '#222222', True),
        ('ruido.png', '0f3208ed3d33e7e514d668b32ddea43bb17eb5c16a91d03cb7cead000742a031', True, '#f9f3e2', '#ffffff', False),
    ]
    for arquivo, digest, valor_ok, fg, bg, contraste_ok in casos:
        imagem = (HERE / arquivo).read_bytes()
        if hashlib.sha256(imagem).hexdigest() != digest:
            raise SystemExit(f'FALHOU: captura histórica alterada: {arquivo}')
        info = analisar_bytes(imagem)
        razao = contraste_wcag(fg, bg)
        if (info['largura'], info['altura']) != (1200, 800) or info['ok'] != valor_ok or (razao >= 4.5) != contraste_ok:
            raise SystemExit(f'FALHOU: resultado mudou: {arquivo}; reavalie a hipótese com evidência atual')
        print(f"{arquivo}: diagnóstico tonal={info['ok']}; contraste textual declarado={razao:.2f}:1")
    print('PASSOU: limite demonstrado, sem certificação de qualidade ou re-renderização.')


if __name__ == '__main__':
    main()
