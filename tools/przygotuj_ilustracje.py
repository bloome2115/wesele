"""Ilustracje z Canvy -> WebP dla strony.
Użycie: python przygotuj_ilustracje.py <folder z PNG z Canvy (1.png, 2.png...)> <assets/img>
Każda grafika: przezroczystość z jasności, jeden kolor tuszu, przycięcie do treści, zmniejszenie."""
import sys, os
import numpy as np
from PIL import Image
INK = (0x7A, 0x24, 0x34)
# numer strony w Canvie -> (nazwa pliku, maks. szerokość, jakość)
# Sceny są „spłaszczane” na białe tło (3x mniejsze pliki niż z przezroczystością);
# na stronie mają mix-blend-mode: multiply, więc biel znika na papierze.
MAP = {
    9:  ('ceremonia', 1000, 70), 10: ('stodola', 1000, 70),  # 11 (stary bus) zastąpiony przez 31
    12: ('bar', 720, 70), 13: ('wrota', 1000, 70), 14: ('sala_lampki', 720, 70),
    15: ('kwiaty_beczka', 640, 70), 16: ('kwiaty_skrzynia', 640, 70), 17: ('kurtyna', 720, 70),
    18: ('sala', 1100, 70),
    20: ('monogram', 640, 90), 21: ('wieza_wisnie', 640, 72), 22: ('tort', 640, 72),
    23: ('bukiet_1', 640, 70), 24: ('bukiet_2', 640, 70),
    2: ('kieliszek', 480, 85), 5: ('butelka', 360, 85),
    30: ('dzwonek', 400, 80), 31: ('bus', 640, 75),  # 27 (stary dzwonek) zastąpiony przez 30
    28: ('parasol', 640, 75), 29: ('sznurek', 1100, 75),
    32: ('stol_swiece', 960, 72),
}
ONLY = {int(x) for x in sys.argv[3:]}  # opcjonalnie: tylko wybrane numery
KEEP_ALPHA = {'monogram', 'kieliszek', 'butelka'}  # obracane / nakładane na linię
src, dst = sys.argv[1], sys.argv[2]
os.makedirs(dst, exist_ok=True)

def ink(im):
    a = np.asarray(im.convert('RGBA')).astype(np.float32)
    lum = 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]
    dark = np.clip((255 - lum - 18) * 255 / 150, 0, 255)
    alpha = np.minimum(dark, a[..., 3]).astype(np.uint8)
    out = np.zeros(a.shape, np.uint8); out[..., 0], out[..., 1], out[..., 2] = INK; out[..., 3] = alpha
    return Image.fromarray(out, 'RGBA')

def trim(im, pad=0.01):
    bb = im.getchannel('A').point(lambda v: 255 if v > 24 else 0).getbbox()
    p = int(max(im.size) * pad)
    return im.crop((max(0, bb[0]-p), max(0, bb[1]-p), min(im.width, bb[2]+p), min(im.height, bb[3]+p)))

for num, (name, mw, q) in MAP.items():
    if ONLY and num not in ONLY: continue
    f = os.path.join(src, f'{num}.png')
    if not os.path.exists(f): print('brak', f); continue
    out = trim(ink(Image.open(f)))
    if out.width > mw: out = out.resize((mw, round(out.height * mw / out.width)), Image.LANCZOS)
    if name not in KEEP_ALPHA:
        bg = Image.new('RGB', out.size, (255, 255, 255)); bg.paste(out, (0, 0), out); out = bg
    p = os.path.join(dst, name + '.webp'); out.save(p, 'WEBP', quality=q, method=4)
    print(f'{name:16s} {out.size}  {os.path.getsize(p)//1024} KB')

# 25: butelka nalewająca do kieliszka — tniemy na górę (butelka) i dół (kieliszek na tacy);
# strużkę między nimi rysuje strona (SVG), żeby dopasować ją do długości planu dnia.
# Okno w poziomie: 30–70% szerokości (środek okna = środek strużki).
if not ONLY or 25 in ONLY:
    f = os.path.join(src, '25.png')
    if os.path.exists(f):
        full = ink(Image.open(f)); Wd, Hd = full.size
        x0, x1 = int(Wd * .30), int(Wd * .70)
        # cały rysunek, przycięty w poziomie do 20–80% (puste boki), pod nakładany tekst planu dnia
        whole = full.crop((int(Wd * .2), 0, int(Wd * .8), Hd)); whole = whole.resize((900, round(whole.height * 900 / whole.width)), Image.LANCZOS)
        p = os.path.join(dst, 'nalewanie.webp'); whole.save(p, 'WEBP', quality=88, method=4); print('nalewanie', whole.size, os.path.getsize(p)//1024, 'KB')
        for nm, (y0, y1) in {}.items():
            part = full.crop((x0, int(Hd * y0), x1, int(Hd * y1)))
            part = part.resize((600, round(part.height * 600 / part.width)), Image.LANCZOS)
            p = os.path.join(dst, nm + '.webp'); part.save(p, 'WEBP', quality=88, method=4)
            print(f'{nm:16s} {part.size}  {os.path.getsize(p)//1024} KB')
