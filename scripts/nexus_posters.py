import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PIL import ImageDraw
from nexus_art import (W, H, OUT, TIERS, TC, TN, AMBER, MUTE, F_NAME, F_DESC,
                       bg_base, footer, outline, art)

CASE_DESC = {
    'common': ('Nothing special...', 'everyone starts somewhere.'),
    'uncommon': ('Better gear.', 'More options.'),
    'rare': ('Rare supplies.', 'Valuable resources.'),
    'legendary': ('Top tier gear.', 'Real power.'),
    'epic': ('Legendary loot.', 'For true survivors.'),
}
TOKEN_DESC = {
    'common': ('Opens the Common case.', 'Small start, small risk.'),
    'uncommon': ('Opens the Uncommon case.', 'Better gear, more options.'),
    'rare': ('Opens the Rare case.', 'Rare supplies, real value.'),
    'legendary': ('Opens the Legendary case.', 'Top tier gear, real power.'),
    'epic': ('Opens the Epic case.', 'Legendary loot, true survivors.'),
}

SLOT = 352
ART_SIZE = 300


def lineup(kind, title, subtitle, descs, foot, out_name):
    bg = bg_base(title, subtitle)
    d = ImageDraw.Draw(bg)
    x0 = (W - len(TIERS) * SLOT) // 2
    for i, t in enumerate(TIERS):
        cx = x0 + i * SLOT + SLOT // 2
        im = art(kind, t, ART_SIZE)
        bg.paste(im, (cx - ART_SIZE // 2, 352), im)
        d.rectangle([cx - 28, 704, cx + 28, 707], fill=TC[t])
        outline(d, (cx, 744), TN[t], F_NAME, TC[t], anchor='mm')
        d.text((cx, 800), descs[t][0], font=F_DESC, fill=MUTE, anchor='ma')
        d.text((cx, 838), descs[t][1], font=F_DESC, fill=MUTE, anchor='ma')
    footer(bg, foot)
    bg.save(os.path.join(OUT, out_name))
    print('ok', out_name)


if __name__ == '__main__':
    lineup('case', 'CASES', 'Five tiers  \u00b7  zombie jackpot inside', CASE_DESC,
           '155 hand-picked rewards, plus items from every other mod you run',
           'poster-cases-1920x1080.png')
    lineup('token', 'CASE TOKENS', 'Spin  \u00b7  Open  \u00b7  Survive', TOKEN_DESC,
           'Tokens drop from safes, treasure and zombie bags, or craft them',
           'poster-tokens-1920x1080.png')
