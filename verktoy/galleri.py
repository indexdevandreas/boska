#!/usr/bin/env python3
"""Lager prosjektgalleriet fra mappa prosjekter/.

Slik legger du til bilder: slipp dem i prosjekter/ (jpg, png, webp eller heic)
og push. GitHub kjører dette skriptet av seg selv (.github/workflows/galleri.yml),
og Cloudflare publiserer resultatet. Du kan også kjøre det selv:

    python3 verktoy/galleri.py

Skriptet
- lager små (600 px) og store (1600 px) WebP-utgaver i bilder/galleri/,
  rettvendt og uten metadata (GPS og kameradata blir ikke med),
- skriver galleriet inn i index.html mellom GALLERI:START og GALLERI:SLUTT,
- sletter utgaver av bilder som er fjernet fra prosjekter/.

Nyeste bilde først (etter når det kom inn i git). Filnavnet blir bildeteksten
for skjermlesere hvis det er ord (for eksempel «nytt-anlegg-ulstein.jpg»);
ellers brukes en vanlig beskrivelse.
"""
import html
import os
import re
import subprocess
import sys

from PIL import Image, ImageOps

try:  # iPhone-bilder (HEIC) når pakken finnes
    import pillow_heif
    pillow_heif.register_heif_opener()
except ImportError:
    pass

ROT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KILDE = os.path.join(ROT, 'prosjekter')
UT = os.path.join(ROT, 'bilder', 'galleri')
SIDE = os.path.join(ROT, 'index.html')
TYPER = ('.jpg', '.jpeg', '.png', '.webp', '.heic', '.heif')
BREDDER = (('liten', 600), ('stor', 1600))
START = '<!-- GALLERI:START'
SLUTT = '<!-- GALLERI:SLUTT -->'
STANDARD_ALT = 'Ventilasjonsarbeid utført av Boska Ventilasjon'


def slug(navn):
    s = os.path.splitext(navn)[0].lower()
    for a, b in (('æ', 'ae'), ('ø', 'o'), ('å', 'a')):
        s = s.replace(a, b)
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-') or 'bilde'


def alt_fra_navn(navn):
    stamme = os.path.splitext(navn)[0]
    ord_ = re.split(r'[-_\s]+', stamme)
    # Bare ord med bokstaver (ikke IMG_1234, UUID-er eller prosjekt-01)
    if len(ord_) >= 2 and all(re.fullmatch(r'[A-Za-zÆØÅæøå]+', o) for o in ord_) \
            and stamme.lower().split('-')[0] not in ('img', 'dsc', 'prosjekt', 'bilde', 'photo'):
        tekst = ' '.join(ord_)
        return tekst[0].upper() + tekst[1:]
    return STANDARD_ALT


def tidspunkt(sti):
    """Når fila kom inn i git (første commit). Ny fil som ikke er committet: nå."""
    try:
        ut = subprocess.run(
            ['git', 'log', '--diff-filter=A', '--format=%ct', '--', os.path.relpath(sti, ROT)],
            cwd=ROT, capture_output=True, text=True, check=True).stdout.split()
        return int(ut[-1]) if ut else 2**31
    except (subprocess.CalledProcessError, FileNotFoundError, ValueError):
        return 2**31


def lag_utgaver(sti, s):
    """Returnerer {navn: (fil, bredde, høyde)}. Hopper over det som er laget fra før."""
    utgaver = {}
    bilde = None
    for navn, maks in BREDDER:
        fil = os.path.join(UT, f'{s}-{navn}.webp')
        if os.path.exists(fil) and os.path.getmtime(fil) >= os.path.getmtime(sti):
            with Image.open(fil) as f:
                utgaver[navn] = (fil, f.width, f.height)
            continue
        if bilde is None:
            bilde = ImageOps.exif_transpose(Image.open(sti)).convert('RGB')
        b = min(maks, bilde.width)
        h = round(bilde.height * b / bilde.width)
        ny = bilde.resize((b, h), Image.LANCZOS) if b != bilde.width else bilde
        ny.save(fil, 'WEBP', quality=78 if navn == 'liten' else 80, method=6)
        utgaver[navn] = (fil, b, h)
    return utgaver


def main():
    os.makedirs(UT, exist_ok=True)
    filer = sorted(f for f in os.listdir(KILDE) if f.lower().endswith(TYPER) and not f.startswith('.'))
    if not filer:
        print('Ingen bilder i prosjekter/.')
    bilder = []
    brukte = set()
    for f in filer:
        sti = os.path.join(KILDE, f)
        s = slug(f)
        while s in brukte:
            s += '-x'
        brukte.add(s)
        try:
            u = lag_utgaver(sti, s)
        except Exception as e:  # ødelagt fil: hopp over, ikke stopp hele galleriet
            print(f'Hoppet over {f}: {e}', file=sys.stderr)
            continue
        bilder.append((tidspunkt(sti), f, s, u))

    # Nyeste først; bilder som kom inn samtidig står i navnerekkefølge
    bilder.sort(key=lambda b: (-b[0], b[1]))

    # Rydd bort utgaver av bilder som er fjernet
    gyldige = {os.path.basename(v[0]) for b in bilder for v in b[3].values()}
    for f in os.listdir(UT):
        if f.endswith('.webp') and f not in gyldige:
            os.remove(os.path.join(UT, f))
            print('Fjernet', f)

    linjer = []
    for i, (_, f, s, u) in enumerate(bilder):
        lf, lb, lh = u['liten']
        sf, sb, sh = u['stor']
        alt = html.escape(alt_fra_navn(f), quote=True)
        form = 'staende' if lh > lb * 1.15 else ('liggende' if lb > lh * 1.15 else 'kvadrat')
        linjer.append(
            f'        <a class="g-bilde g-{form}" href="/bilder/galleri/{os.path.basename(sf)}" '
            f'data-b="{sb}" data-h="{sh}">'
            f'<img src="/bilder/galleri/{os.path.basename(lf)}" width="{lb}" height="{lh}" alt="{alt}" '
            f'loading="lazy" decoding="async"></a>')

    side = open(SIDE, encoding='utf-8').read()
    a = side.find(START)
    b = side.find(SLUTT)
    if a < 0 or b < 0:
        sys.exit('Fant ikke GALLERI:START / GALLERI:SLUTT i index.html')
    a_slutt = side.index('-->', a) + 3
    ny = side[:a_slutt] + '\n' + '\n'.join(linjer) + '\n        ' + side[b:]
    if ny != side:
        open(SIDE, 'w', encoding='utf-8').write(ny)
        print(f'Galleriet oppdatert: {len(bilder)} bilder.')
    else:
        print(f'Galleriet er uendret: {len(bilder)} bilder.')


if __name__ == '__main__':
    main()
