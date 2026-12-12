"""Общие заготовки для картинок витрины Nexus.

Ни в одном кадре нет версии мода или игры: мод обновляется, а постеры
остаются теми же, перерисовывать при каждом релизе не нужно.
"""

import os
from PIL import Image, ImageDraw, ImageFont

BASE = r'D:\AI_Work\CasesMod'
ART = os.path.join(BASE, 'art', 'by-tier')
OUT = os.path.join(BASE, 'nexus')

W, H = 1920, 1080
BRAND = 'FOR 7 DAYS TO DIE'

TIERS = ['common', 'uncommon', 'rare', 'legendary', 'epic']
TC = {'common': (160, 160, 170), 'uncommon': (90, 200, 110), 'rare': (90, 150, 255),
      'legendary': (230, 170, 60), 'epic': (180, 90, 230)}
TN = {'common': 'COMMON', 'uncommon': 'UNCOMMON', 'rare': 'RARE',
      'legendary': 'LEGENDARY', 'epic': 'EPIC'}

AMBER = (200, 160, 90)
BONE = (232, 222, 205)
MUTE = (150, 150, 156)
DIM = (122, 118, 112)


def font(name, size):
    return ImageFont.truetype(os.path.join(r'C:\Windows\Fonts', name), size)


F_TITLE = font('impact.ttf', 128)
F_SUB = font('arialbd.ttf', 38)
F_NAME = font('arialbd.ttf', 42)
F_DESC = font('arial.ttf', 27)
F_FOOT = font('arial.ttf', 27)
F_BRAND = font('arialbd.ttf', 21)


def outline(d, xy, s, f, fill, ow=3, anchor=None):
    x, y = xy
    for dx in range(-ow, ow + 1):
        for dy in range(-ow, ow + 1):
            if dx * dx + dy * dy <= ow * ow:
                d.text((x + dx, y + dy), s, font=f, fill=(0, 0, 0), anchor=anchor)
    d.text((x, y), s, font=f, fill=fill, anchor=anchor)


def bg_base(title, subtitle):
    bg = Image.new('RGB', (W, H), (6, 6, 9))
    d = ImageDraw.Draw(bg, 'RGBA')
    for y in range(H):
        t = y / H
        d.line([(0, y), (W, y)], fill=(int(6 + 26 * t), int(6 + 10 * t), int(9 + 8 * t)))
    glow = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for r in range(700, 0, -10):
        a = int(60 * (1 - r / 700))
        gd.ellipse([W / 2 - r * 1.6, H - r * 0.5, W / 2 + r * 1.6, H + r * 0.5],
                   fill=(180, 40, 10, a))
    bg = Image.alpha_composite(bg.convert('RGBA'), glow).convert('RGB')
    d = ImageDraw.Draw(bg)
    outline(d, (80, 66), title, F_TITLE, BONE)
    d.text((84, 236), subtitle, font=F_SUB, fill=AMBER)
    d.text((W - 84, 104), BRAND, font=F_BRAND, fill=DIM, anchor='rm')
    d.rectangle([0, 0, W - 1, H - 1], outline=(0, 0, 0), width=12)
    d.line([(0, H - 8), (W, H - 8)], fill=(179, 11, 11), width=5)
    return bg


def footer(bg, text):
    d = ImageDraw.Draw(bg)
    d.line([(80, 944), (W - 80, 944)], fill=(58, 44, 30), width=2)
    d.text((W / 2, 984), text, font=F_FOOT, fill=(138, 138, 144), anchor='mm')


def art(kind, tier, size):
    im = Image.open(os.path.join(ART, '%s_%s.png' % (kind, tier))).convert('RGBA')
    return im.resize((size, size), Image.LANCZOS)
