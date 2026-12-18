"""Casa — envia as notificações dos pedidos (GitHub Action avisos.yml, de 5 em 5 minutos).

Quando alguém pede uma compra ou uma tarefa, põe uma conta das compras ou paga uma conta, a app escreve um aviso por pessoa em
compras/familia/avisos/<chave> = {para, de, tipo: 'compra'|'tarefa'|'conta'|'pago', texto, ref, criado}.
Cada telemóvel que ligou as notificações (separador Início) está em compras/familia/push/<nome>/<chave> = {endpoint, keys:{p256dh, auth}}.
Este script junta os avisos de cada pessoa numa só notificação (Web Push, RFC 8291 + VAPID RFC 8292) e apaga-os.
Não avisa do que entretanto já foi comprado ou feito; avisos com mais de 12 h deitam-se fora;
telemóveis que já não existem (404/410) saem da lista. Se a app da pessoa estiver aberta, ela própria apaga os avisos
(já os mostrou no ecrã), por isso não chega nada repetido.

Precisa do segredo VAPID_PRIVATE (chave privada, base64url de 32 bytes) nas definições do repositório:
Settings → Secrets and variables → Actions → New repository secret. A chave pública correspondente está no index.html
(PUSH_CHAVE). Feito a partir do scripts/push.py da Fora da Caixa. Só usa a biblioteca padrão + cryptography.
Uso: VAPID_PRIVATE=... python3 scripts/push.py      (CASA_DB=<endereço> para testar com outra base de dados)
"""
import base64, hashlib, hmac, json, os, re, struct, sys, time, urllib.error, urllib.parse, urllib.request
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

AQUI = os.path.dirname(os.path.abspath(__file__))
BASE = 'compras/familia'
SUB = 'https://brunomvcarmo.github.io/Casa/'   # contacto do remetente (VAPID "sub")
VALIDADE = 12 * 3600


def b64d(s): return base64.urlsafe_b64decode(s + '=' * (-len(s) % 4))
def b64e(b): return base64.urlsafe_b64encode(b).rstrip(b'=').decode()


def endereco_db():
    if os.environ.get('CASA_DB'): return os.environ['CASA_DB'].rstrip('/')
    html = open(os.path.join(AQUI, '..', 'index.html'), encoding='utf8').read()
    return re.search(r"const DB=window\.__DB\|\|'([^']+)'", html).group(1).rstrip('/')


DB = endereco_db()
def url(caminho): return f'{DB}/{BASE}/{caminho}.json'
def pedir(metodo, caminho, corpo=None):
    req = urllib.request.Request(url(caminho), method=metodo, data=None if corpo is None else json.dumps(corpo).encode())
    with urllib.request.urlopen(req, timeout=20) as r: return json.loads(r.read() or b'null')


def hkdf(salt, ikm, info, n):
    prk = hmac.new(salt, ikm, hashlib.sha256).digest()
    return hmac.new(prk, info + b'\x01', hashlib.sha256).digest()[:n]


def encriptar(texto, p256dh, auth):
    """RFC 8291 (aes128gcm): devolve o corpo do pedido."""
    ua_pub = b64d(p256dh); segredo = b64d(auth)
    eph = ec.generate_private_key(ec.SECP256R1())
    as_pub = eph.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
    partilhado = eph.exchange(ec.ECDH(), ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), ua_pub))
    ikm = hkdf(segredo, partilhado, b'WebPush: info\x00' + ua_pub + as_pub, 32)
    salt = os.urandom(16)
    cek = hkdf(salt, ikm, b'Content-Encoding: aes128gcm\x00', 16)
    nonce = hkdf(salt, ikm, b'Content-Encoding: nonce\x00', 12)
    cifrado = AESGCM(cek).encrypt(nonce, texto + b'\x02', None)
    return salt + struct.pack('>I', 4096) + bytes([len(as_pub)]) + as_pub + cifrado


def vapid(endpoint, chave):
    """RFC 8292: cabeçalho Authorization com um JWT ES256 assinado pela chave privada."""
    u = urllib.parse.urlparse(endpoint)
    cab = b64e(json.dumps({'typ': 'JWT', 'alg': 'ES256'}).encode())
    corpo = b64e(json.dumps({'aud': f'{u.scheme}://{u.netloc}', 'exp': int(time.time()) + 12 * 3600, 'sub': SUB}).encode())
    r, s = decode_dss_signature(chave.sign(f'{cab}.{corpo}'.encode(), ec.ECDSA(hashes.SHA256())))
    jwt = f'{cab}.{corpo}.{b64e(r.to_bytes(32, "big") + s.to_bytes(32, "big"))}'
    pub = chave.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
    return f'vapid t={jwt}, k={b64e(pub)}'


def enviar(sub, dados, chave):
    corpo = encriptar(json.dumps(dados, ensure_ascii=False).encode(), sub['keys']['p256dh'], sub['keys']['auth'])
    req = urllib.request.Request(sub['endpoint'], data=corpo, method='POST', headers={
        'Content-Encoding': 'aes128gcm', 'Content-Type': 'application/octet-stream', 'TTL': str(VALIDADE), 'Urgency': 'normal',
        'Authorization': vapid(sub['endpoint'], chave)})
    try:
        with urllib.request.urlopen(req, timeout=20) as r: return r.status
    except urllib.error.HTTPError as e: return e.code


def ainda_vale(av, tudo):
    """Não avisar do que já foi comprado, feito ou apagado entretanto."""
    ref = av.get('ref') or ''
    if ref.startswith('itens/'):
        it = (tudo.get('itens') or {}).get(ref[6:])
        return bool(it) and it.get('state') != 'bought'
    if ref.startswith('tarefas/'):
        t = (tudo.get('tarefas') or {}).get(ref[8:])
        return bool(t) and not t.get('done')
    if ref.startswith('contas/'):
        c = (tudo.get('contas') or {}).get(ref[7:])
        return bool(c) and bool(c.get('pago')) == (av.get('tipo') == 'pago')
    return True


def juntar(lista):
    """Uma notificação por pessoa: título e texto a partir de todos os avisos dela."""
    lista = sorted(lista, key=lambda a: a.get('criado', 0))
    tarefas = [a for a in lista if a.get('tipo') == 'tarefa']
    compras = [a for a in lista if a.get('tipo') == 'compra']
    contas = [a for a in lista if a.get('tipo') == 'conta']
    pagos = [a for a in lista if a.get('tipo') == 'pago']
    quem = []
    for a in lista:
        if a.get('de') and a['de'] not in quem: quem.append(a['de'])
    def nomes(xs):
        t = [x.get('texto', '') for x in xs]
        return t[0] if len(t) == 1 else ', '.join(t[:-1]) + ' e ' + t[-1]
    if len(lista) == 1:
        a = lista[0]
        de = a.get('de', 'Alguém')
        if a.get('tipo') == 'tarefa':
            titulo = f"{de} pediu-te uma tarefa" if a.get('paraMim') else f"{de} pediu uma tarefa"
        elif a.get('tipo') == 'conta':
            titulo = f"{de} pôs uma conta das compras"
        elif a.get('tipo') == 'pago':
            titulo = f"{de} pagou-te"
        else:
            titulo = f"{de} pediu uma compra"
        texto = a.get('texto', '')
    else:
        de = quem[0] if len(quem) == 1 else 'A família'
        partes = []
        if tarefas: partes.append('1 tarefa' if len(tarefas) == 1 else f'{len(tarefas)} tarefas')
        if compras: partes.append('1 compra' if len(compras) == 1 else f'{len(compras)} compras')
        titulo = f"{de} pediu {' e '.join(partes)}" if not (contas or pagos) else f'{len(lista)} novidades na Casa'
        linhas = []
        if tarefas: linhas.append('Tarefas: ' + nomes(tarefas))
        if compras: linhas.append('Compras: ' + nomes(compras))
        if contas: linhas.append('Contas: ' + nomes(contas))
        if pagos: linhas.append('Pagaram-te: ' + nomes(pagos))
        texto = '\n'.join(linhas)
    ir = 'contas' if (contas or pagos) else 'tarefas' if tarefas else 'compras'
    return {'titulo': titulo, 'texto': texto[:300], 'url': f'./?ir={ir}', 'tag': 'casa-pedidos'}


def main():
    priv = re.sub(r'[\s"\'`]', '', os.environ.get('VAPID_PRIVATE', ''))   # sem espaços, quebras de linha nem aspas coladas por engano
    priv = priv.split('=', 1)[1] if priv.upper().startswith('VAPID_PRIVATE=') else priv
    if not priv:
        print('Falta o segredo VAPID_PRIVATE: as notificações não são enviadas (ver o início deste ficheiro).'); return
    try: bruto = b64d(priv)
    except Exception: bruto = b''
    if len(bruto) != 32:   # não falha a Action (senão o GitHub manda um e-mail a cada 5 min): só avisa no registo
        print(f'O segredo VAPID_PRIVATE não é uma chave privada válida: tem {len(priv)} caracteres (devia ter 43)'
              + (' — parece a chave PÚBLICA (87 caracteres, começa por B)' if len(bruto) == 65 else '') + '. As notificações não são enviadas.')
        return
    chave = ec.derive_private_key(int.from_bytes(bruto, 'big'), ec.SECP256R1())
    fila = pedir('GET', 'avisos') or {}
    if not fila: print('fila vazia'); return
    tudo = pedir('GET', '') or {}
    subs = tudo.get('push') or {}
    agora = time.time() * 1000
    por_pessoa = {}
    for k, av in fila.items():
        pedir('DELETE', f'avisos/{k}')   # primeiro apaga: um aviso nunca vai duas vezes
        if not isinstance(av, dict) or agora - av.get('criado', 0) > VALIDADE * 1000: continue
        if not ainda_vale(av, tudo): continue
        por_pessoa.setdefault(av.get('para'), []).append(av)
    for para, lista in por_pessoa.items():
        dados = juntar(lista)
        for sk, sub in list((subs.get(para) or {}).items()):
            try: st = enviar(sub, dados, chave)
            except Exception as e: print('erro', para, type(e).__name__, e); continue
            print(para, sk[:8], st, dados['titulo'])
            if st in (404, 410): pedir('DELETE', f'push/{para}/{sk}')   # telemóvel que já não existe
    print('avisos na fila', len(fila), '· pessoas avisadas', len(por_pessoa))


if __name__ == '__main__':
    main()
