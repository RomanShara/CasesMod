import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PIL import Image, ImageDraw, ImageFilter
from nexus_art import ART, OUT, TIERS, TC, font

W, H = 1400, 400

F_TITLE = font('impact.ttf', 118)
F_SUB = font('arialbd.ttf', 30)
F_SMALL = font('arial.ttf', 22)


def text_outline(d, xy, s, f, fill, outline=(0, 0, 0), w=3):
    x, y = xy
    for dx in range(-w, w + 1):
        for dy in range(-w, w + 1):
            if dx * dx + dy * dy <= w * w:
                d.text((x + dx, y + dy), s, font=f, fill=outline)
    d.text((x, y), s, font=f, fill=fill)


def make_bg():
    bg = Image.new('RGB', (W, H), (5, 5, 8))
    d = ImageDraw.Draw(bg, 'RGBA')
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=(int(5 + 22 * t), int(5 + 8 * t), int(8 + 6 * t)))
    glow = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for r in range(420, 0, -6):
        a = int(70 * (1 - r / 420))
        gd.ellipse([W / 2 - r * 1.8, H - r * 0.45, W / 2 + r * 1.8, H + r * 0.45],
                   fill=(180, 40, 10, a))
    bg = Image.alpha_composite(bg.convert('RGBA'), glow).convert('RGB')
    d = ImageDraw.Draw(bg)
    d.rectangle([0, 0, W - 1, H - 1], outline=(0, 0, 0), width=10)
    d.line([(0, H - 6), (W, H - 6)], fill=(179, 11, 11), width=4)
    return bg


def load_token(tier, size):
    im = Image.open(os.path.join(ART, 'token_%s.png' % tier)).convert('RGBA')
    return im.resize((size, size), Image.LANCZOS)


def build_header(tokens_y=125, token_size=150, glow_alpha=0, out_path=None, tokens_x=None, dots=True):
    bg = make_bg()
    d = ImageDraw.Draw(bg)
    text_outline(d, (60, 60), 'CASE ROULETTE', F_TITLE, (232, 222, 205))
    d.text((64, 200), 'SPIN  \u00b7  OPEN  \u00b7  SURVIVE', font=F_SUB, fill=(200, 160, 90))
    d.text((64, 245), '5 tiers  \u00b7  zombie jackpot  \u00b7  boosted gear  \u00b7  7 Days to Die',
           font=F_SMALL, fill=(150, 150, 155))
    if dots:
        for i, t in enumerate(TIERS):
            x = 64 + i * 26
            d.ellipse([x, 300, x + 16, 316], fill=TC[t])
    step = 106
    if tokens_x is None:
        tokens_x = W - 36 - (len(TIERS) - 1) * step - token_size
    x = tokens_x
    for t in TIERS:
        tok = load_token(t, token_size)
        if glow_alpha:
            glow = tok.copy()
            bg2 = Image.new('RGBA', tok.size, (0, 0, 0, 0))
            m = tok.split()[3].point(lambda a: min(255, int(a * glow_alpha)))
            bg2.paste(Image.new('RGBA', tok.size, TC[t] + (0,)), (0, 0), m)
            bg2 = bg2.filter(ImageFilter.GaussianBlur(8))
            bg.paste(bg2, (x - 6, tokens_y - 6), bg2)
        bg.paste(tok, (x, tokens_y), tok)
        x += step
    if out_path:
        bg.save(out_path)
    return bg


if __name__ == '__main__':
    build_header(out_path=os.path.join(OUT, 'header-1400x400.png'))
    print('static ok')

    CARDS = [('W', (200, 60, 60), 'M60'), ('A', (220, 170, 60), '7.62'),
             ('M', (120, 170, 230), 'MOD'), ('SP', (230, 230, 120), '+5'),
             ('B', (180, 120, 230), 'BUFF'), ('Z', (150, 150, 150), 'ZED'),
             ('W', (90, 150, 255), 'AK'), ('A', (220, 170, 60), 'SHELL')]
    F_CARD = font('arialbd.ttf', 26)
    F_CT = font('arial.ttf', 16)
    CW, CH, GAP = 120, 64, 10
    strip_w = len(CARDS) * (CW + GAP)
    tile = Image.new('RGBA', (strip_w, CH), (0, 0, 0, 0))
    td = ImageDraw.Draw(tile)
    for i, (ch, col, sub) in enumerate(CARDS):
        x0 = i * (CW + GAP)
        td.rounded_rectangle([x0, 0, x0 + CW, CH], radius=10,
                             fill=(14, 14, 18, 235), outline=col + (255,), width=3)
        td.text((x0 + CW / 2, 20), ch, font=F_CARD, fill=col + (255,), anchor='mm')
        td.text((x0 + CW / 2, 48), sub, font=F_CT, fill=(200, 200, 200, 255), anchor='mm')

    double = Image.new('RGBA', (strip_w * 2, CH), (0, 0, 0, 0))
    double.paste(tile, (0, 0))
    double.paste(tile, (strip_w, 0))
    steps = list(range(0, strip_w + 1, 65))
    offs = steps + steps[-2:0:-1]
    frames = []
    for n, dx in enumerate(offs):
        fr = build_header(tokens_y=125, token_size=150, dots=False,
                          glow_alpha=0.25 + 0.45 * abs(n - len(offs) / 2) / (len(offs) / 2)).convert('RGBA')
        strip = double.crop((dx, 0, dx + 1400, CH))
        fr.paste(strip, (0, 400 - CH - 24), strip)
        d = ImageDraw.Draw(fr)
        d.polygon([(700 - 14, 400 - CH - 40), (700 + 14, 400 - CH - 40), (700, 400 - CH - 24)],
                  fill=(200, 20, 20, 255))
        frames.append(fr.quantize(colors=256, method=2))
    frames[0].save(os.path.join(OUT, 'header-anim-1400x400.gif'), save_all=True,
                   append_images=frames[1:], duration=110, loop=0)
    print('anim ok', os.path.getsize(os.path.join(OUT, 'header-anim-1400x400.gif')))
