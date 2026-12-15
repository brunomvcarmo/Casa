"""Marca uma versão nova: escreve versao.txt e a const APP_VER no index.html.
Os telemóveis com a app aberta veem a diferença e recarregam sozinhos.
Correr antes de cada publicação:  python3 scripts/versao.py"""
import re, time, pathlib
raiz = pathlib.Path(__file__).resolve().parent.parent
v = time.strftime('%Y%m%d%H%M%S', time.gmtime())
(raiz / 'versao.txt').write_text(v + '\n')
p = raiz / 'index.html'
s = p.read_text()
s, n = re.subn(r"const APP_VER='\d+'", f"const APP_VER='{v}'", s)
assert n == 1, 'APP_VER não encontrado no index.html'
p.write_text(s)
print('versão', v)
