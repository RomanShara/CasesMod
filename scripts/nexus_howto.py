import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PIL import ImageDraw
from nexus_art import W, H, OUT, AMBER, MUTE, font, bg_base, outline, art

F_STEP = font('arialbd.ttf', 40)
F_TXT = font('arial.ttf', 29)
F_CARD = font('arialbd.ttf', 30)

bg = bg_base('HOW IT WORKS', 'Three steps to the jackpot')
d = ImageDraw.Draw(bg)

STEPS = [
    ('token', 'rare', 150, '1. GET A TOKEN', (150, 200, 255),
     'Loot it from safes, treasure', 'and zombie bags, or craft it.', MUTE),
    ('case', 'rare', 760, '2. USE IT + CASE', (150, 200, 255),
     'Select the token, press', 'Use. The reel spins.', MUTE),
    ('token', 'epic', 1370, '3. WIN... OR ELSE', (255, 120, 120),
     'Guns, mods, skill points...', 'or a ZOMBIE JACKPOT.', (238, 130, 118)),
]

for kind, tier, x, head, col, l1, l2, l2col in STEPS:
    im = art(kind, tier, 220)
    bg.paste(im, (x, 320), im)
    outline(d, (x, 578), head, F_STEP, col)
    d.text((x, 640), l1, font=F_TXT, fill=MUTE)
    d.text((x, 678), l2, font=F_TXT, fill=l2col)

for ax in (620, 1230):
    d.polygon([(ax, 410), (ax + 60, 450), (ax, 490)], fill=AMBER)

# --- лента рулетки: сплошная полоса с ячейками и указателем ---
BAND = [120, 790, 1800, 960]
d.rounded_rectangle(BAND, radius=12, fill=(10, 10, 13), outline=(46, 40, 34), width=3)

CELLS = [('A', (220, 170, 60)), ('M', (120, 170, 230)), ('W', (200, 60, 60)),
         ('Z', (170, 170, 176)), ('SP', (230, 230, 120)), ('B', (180, 120, 230)),
         ('A', (220, 170, 60))]
CW, GAP = 192, 14
total = len(CELLS) * CW + (len(CELLS) - 1) * GAP
x = 140 + (1640 - total) // 2
MID = len(CELLS) // 2

for i, (ch, col) in enumerate(CELLS):
    cx = x + CW // 2
    hit = i == MID
    d.rounded_rectangle([x, 805, x + CW, 945], radius=10,
                        fill=(26, 20, 16) if hit else (15, 15, 19),
                        outline=(200, 40, 20) if hit else col, width=4 if hit else 3)
    d.text((cx, 875), ch, font=F_CARD,
           fill=(255, 210, 150) if hit else col, anchor='mm')
    x += CW + GAP

mid_x = 140 + (1640 - total) // 2 + MID * (CW + GAP) + CW // 2
d.polygon([(mid_x - 16, 760), (mid_x + 16, 760), (mid_x, 786)], fill=(200, 20, 20))

bg.save(os.path.join(OUT, 'poster-howto-1920x1080.png'))
print('ok howto')
