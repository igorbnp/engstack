"""Caçar funcional: três rotas locais com oráculos absolutos (12 cenários)."""
from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
import wave
import zlib

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from ferramentas.criacao.som import ler_wav_bytes

PRETO, BRANCO = '#000000', '#ffffff'
CLARO = {'--cor-texto': PRETO, '--cor-fundo': BRANCO, '--cor-superficie': BRANCO,
         '--cor-texto-suave': PRETO, '--cor-destaque': PRETO,
         '--cor-destaque-texto': BRANCO, '--cor-borda': PRETO}
ESCURO = {k: BRANCO if v == PRETO else PRETO for k, v in CLARO.items()}
SAIDAS = {'tokens.css', 'tokens.json', 'ThemeTokens.qml'}


def evento(**obj):
    print(json.dumps(obj, ensure_ascii=True, sort_keys=True))


def sha(data):
    return hashlib.sha256(data).hexdigest()


def cli(modulo, *args):
    return subprocess.run([sys.executable, '-B', '-m', f'ferramentas.criacao.{modulo}', *map(str,args)],
                          cwd=ROOT, capture_output=True, encoding='utf-8', timeout=5)


def css(sem_ultimo):
    def declarations(d):
        itens = [f'  {k}: {v}' for k,v in d.items()]
        return ';\n'.join(itens) + ('\n' if sem_ultimo else ';\n')
    return ':root {\n' + declarations(CLARO) + '}\n:root[data-tema="escuro"] {\n' + declarations(ESCURO) + '}\n'


def chunk(kind, contents):
    return struct.pack('>I', len(contents)) + kind + contents + struct.pack('>I', zlib.crc32(kind+contents)&0xffffffff)


def png_fixture(w, h, rows):
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB',w,h,8,0,0,0,0))
            + chunk(b'IDAT',zlib.compress(b''.join(b'\0'+r for r in rows))) + chunk(b'IEND',b''))


def ler_png_saida(data):
    # Leitor independente limitado ao artefato cinza/filter0 produzido pelo exportador.
    assert data[:8] == b'\x89PNG\r\n\x1a\n'
    pos=8; idat=[]; dims=None
    while pos<len(data):
        n,kind=struct.unpack('>I4s',data[pos:pos+8]); contents=data[pos+8:pos+8+n];pos+=12+n
        if kind==b'IHDR':
            w,h,*fmt=struct.unpack('>IIBBBBB',contents);assert fmt==[8,0,0,0,0];dims=(w,h)
        elif kind==b'IDAT': idat.append(contents)
    assert dims is not None;w,h=dims;raw=zlib.decompress(b''.join(idat));assert len(raw)==h*(w+1)
    rows=[]
    for y in range(h):
        off=y*(w+1);assert raw[off]==0;rows.append(raw[off+1:off+1+w])
    return dims, rows


class CacarCriacao(unittest.TestCase):
    def test_tokens(self):
        primeiro = None
        with tempfile.TemporaryDirectory() as tmp:
            for caso in ('T1','T2','T3','T4'):
                with self.subTest(caso=caso):
                    pasta=Path(tmp)/caso; (pasta/'tokens').mkdir(parents=True)
                    (pasta/'tokens/base.css').write_text(css(caso=='T2'),encoding='utf-8')
                    out=pasta/'dist'
                    ger=cli('tokens','--raiz',pasta,'--saida',out)
                    arquivos={f.name:f.read_bytes() for f in out.iterdir()} if out.is_dir() else {}
                    evento(caso=caso, etapa='geracao', rc=ger.returncode, arquivos={k:sha(v) for k,v in arquivos.items()})
                    self.assertEqual(ger.returncode,0,ger.stderr)
                    self.assertEqual(set(arquivos),SAIDAS)
                    self.assertTrue(all(b'\r' not in b and not b.startswith(b'\xef\xbb\xbf') for b in arquivos.values()))
                    doc=json.loads(arquivos['tokens.json'])
                    self.assertEqual(doc['temas'],{'claro':CLARO,'escuro':ESCURO})
                    self.assertEqual(set(doc['contraste']),{'claro','escuro'})
                    self.assertTrue(all(len(x)==9 and set(x.values())=={21} for x in doc['contraste'].values()))
                    if caso=='T1': primeiro=arquivos
                    if caso=='T2': self.assertEqual(arquivos,primeiro)
                    if caso in ('T3','T4'):
                        if caso=='T4':
                            alvo=out/'tokens.css';alvo.write_bytes(alvo.read_bytes().replace(b'\n',b'\r\n'))
                        antes={f.name:f.read_bytes() for f in out.iterdir()}
                        check=cli('tokens','--raiz',pasta,'--saida',out,'--check')
                        depois={f.name:f.read_bytes() for f in out.iterdir()}
                        evento(caso=caso,etapa='check',rc=check.returncode,preservado=antes==depois)
                        self.assertEqual(check.returncode,0 if caso=='T3' else 1,check.stdout)
                        self.assertEqual(depois,antes)

    def test_notan(self):
        with tempfile.TemporaryDirectory() as tmp:
            for caso,w,h,rows,dims,esperado in (
                ('N1',2,2,[b'\xff'*2]*2,(2,2),[bytes([228])*2]*2),
                ('N2',240,1,[b'\xff'*240],(240,1),[bytes([228])*240]),
                ('N3',241,1,[b'\xff'*241],(121,1),[bytes([228])*121]),
                ('N4',241,3,[b'\0'*240+b'\xff']*3,(121,2),[bytes([28])*120+bytes([228])]*2),
            ):
                with self.subTest(caso=caso):
                    png=Path(tmp)/(caso+'.png'); original=png_fixture(w,h,rows);png.write_bytes(original)
                    p=cli('valor',png);saida=png.with_name(png.stem+'-notan.png').read_bytes()
                    obs,px=ler_png_saida(saida)
                    evento(caso=caso,rc=p.returncode,dims=list(obs),tons=dict(Counter(b''.join(px))),
                           ultima_coluna=[r[-1] for r in px],entrada_sha=sha(original),saida_sha=sha(saida))
                    self.assertEqual((p.returncode,obs,px),(1,dims,esperado),p.stdout)
                    self.assertEqual(png.read_bytes(),original)

    def test_pcm(self):
        def signed(v,n): return int(v).to_bytes(n,'little',signed=True)
        casos=(('W1',1,1,bytes([0,128,255]),[[-1.,0.,127/128]]),
               ('W2',2,1,b''.join(signed(v,2) for v in (-32768,0,32767)),[[-1.,0.,32767/32768]]),
               ('W3',3,1,b''.join(signed(v,3) for v in (-8388608,0,8388607)),[[-1.,0.,8388607/8388608]]),
               ('W4',4,2,b''.join(signed(v,4) for v in (-2147483648,0,2147483647,-1073741824)),[[-1.,2147483647/2147483648],[0.,-0.5]]))
        for caso,n,channels,raw,esperado in casos:
            with self.subTest(caso=caso):
                buf=io.BytesIO()
                with wave.open(buf,'wb') as f:
                    f.setnchannels(channels);f.setsampwidth(n);f.setframerate(8000);f.writeframes(raw)
                data=buf.getvalue();obs=ler_wav_bytes(data)
                evento(caso=caso,observado=obs,fixture_sha=sha(data))
                self.assertEqual(obs,(esperado,8000,n*8))
