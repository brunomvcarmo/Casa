"""Desenha o ícone (casa branca com um visto amarelo sobre azul cobalto com cantos de azulejo).
python3 scripts/icone.py  ->  icones/icone-512/192/180/32.png"""
import pathlib
from PIL import Image, ImageDraw
raiz = pathlib.Path(__file__).resolve().parent.parent
S = 1024
AZ, AZ2, SOL, W = (27, 75, 155), (15, 47, 110), (255, 197, 61), (255, 255, 255)
im = Image.new('RGB', (S, S), AZ)
d = ImageDraw.Draw(im)
# fundo em degradê (de cima para baixo) e cantos de azulejo
for y in range(S):
    t = y / S
    d.line([(0, y), (S, y)], fill=tuple(int(AZ[i] + (AZ2[i] - AZ[i]) * t) for i in range(3)))
lin = (70, 112, 190)
for cx, cy in ((0, 0), (S, 0), (0, S), (S, S)):
    for r in (150, 230):
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=lin, width=14)
# casa
d.polygon([(512, 230), (800, 470), (800, 800), (224, 800), (224, 470)], fill=W)
d.rounded_rectangle((224, 470, 800, 800), 36, fill=W)
d.polygon([(512, 196), (860, 486), (816, 540), (512, 287), (208, 540), (164, 486)], fill=W)
# porta
d.rounded_rectangle((440, 590, 584, 800), 24, fill=AZ2)
# visto amarelo
d.ellipse((620, 590, 900, 870), fill=SOL)
d.line([(690, 732), (745, 787), (835, 680)], fill=(43, 32, 0), width=42, joint='curve')
for n, px in (('512', 512), ('192', 192), ('180', 180), ('32', 32)):
    im.resize((px, px), Image.LANCZOS).save(raiz / 'icones' / f'icone-{n}.png', optimize=True)
print('ícones feitos')
