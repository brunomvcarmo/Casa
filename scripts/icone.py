"""Desenha o ícone (cesto de compras branco com um visto amarelo sobre vermelho).
python3 scripts/icone.py  ->  icones/icone-512/192/180/32.png"""
import pathlib
from PIL import Image, ImageDraw
raiz = pathlib.Path(__file__).resolve().parent.parent
S = 1024
im = Image.new('RGB', (S, S), '#d8392b')
d = ImageDraw.Draw(im)
W = (255, 255, 255)
# asa do cesto
d.arc((300, 170, 724, 560), 180, 360, fill=W, width=56)
# borda e corpo do cesto (trapézio)
d.rounded_rectangle((190, 380, 834, 470), 40, fill=W)
d.polygon([(240, 470), (784, 470), (720, 820), (304, 820)], fill=W)
# riscas do cesto
for x in (400, 512, 624):
    d.line([(x, 520), (x + (x - 512) * 0.12, 770)], fill='#d8392b', width=34)
# visto amarelo
d.ellipse((620, 600, 900, 880), fill='#ffcf33')
d.line([(690, 742), (745, 797), (835, 690)], fill='#1c1a18', width=40, joint='curve')
for n, px in (('512', 512), ('192', 192), ('180', 180), ('32', 32)):
    im.resize((px, px), Image.LANCZOS).save(raiz / 'icones' / f'icone-{n}.png', optimize=True)
print('ícones feitos')
