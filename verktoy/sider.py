#!/usr/bin/env python3
"""Bygger alle sidene til Boska Ventilasjon: forsiden, undersidene, personvern og 404,
pluss sitemap.xml og llms.txt. Menyen, bunnen og de strukturerte dataene står ett sted (her).

    python3 verktoy/sider.py && python3 verktoy/galleri.py

Galleriet fylles inn av galleri.py (mellom GALLERI:START og GALLERI:SLUTT).
All tekst er fra Tommy (briefen) eller fra den gamle siden. Ikke legg til tall,
årstall, sertifiseringer eller prosjekter han ikke har gitt oss.
"""
import html
import json
import os
import re

ROT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOMENE = 'https://boskaror.no'   # bytt til https://www.boskavent.no når domenet er flyttet
DATO = '2026-11-28'
TLF = '941&nbsp;68&nbsp;653'
TLF_RA = '941 68 653'
TEL = 'tel:+4794168653'
EPOST = 'post@boskavent.no'
esc = html.escape

PIL = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>'
RING = ('<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.8 19.8 0 0 1-8.63-3.07 '
        '19.5 19.5 0 0 1-6-6 19.8 19.8 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72c.13.96.36 1.9.7 2.81a2 2 0 0 1-.45 '
        '2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45c.91.34 1.85.57 2.81.7A2 2 0 0 1 22 16.92z"/></svg>')
NED = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg>'

TJENESTER = [
    # slug, kort navn, langt navn, bilde (galleri-navn eller None), kort tekst
    ('ventilasjonsanlegg', 'Levering og montering', 'Levering og montering av ventilasjonsanlegg', 'prosjekt-08',
     'Nye ventilasjonsanlegg i boliger, offentlige bygg, næringsbygg og industri. Jeg ser på bygget sammen med deg før jeg gir pris.'),
    ('oppgradering', 'Oppgradering og utskifting', 'Oppgradering og utskifting av ventilasjonsanlegg', 'prosjekt-05',
     'Har du et eldre anlegg som ikke gjør jobben lenger? Jeg oppgraderer det eller bytter det ut.'),
    ('service', 'Service og feilsøking', 'Service, vedlikehold og feilsøking', 'prosjekt-01',
     'Jeg holder anlegget i god stand, og finner feilen når noe ikke virker som det skal.'),
    ('kanalrens', 'Kanalrens', 'Kanalrens med innregulering', None,
     'Jeg renser kanaler og ventiler og regulerer inn anlegget. Du får før- og etterbilder og en rapport.'),
]
MENY = [(s, k) for s, k, *_ in TJENESTER] + [('befaring', 'Gratis befaring')]
KUNDER = [('privat', 'Private boliger'), ('borettslag', 'Borettslag og sameier'), ('naering', 'Næring, offentlig og industri')]
ARTIKLER = [
    # slug, tittel, utdrag, bilde (fil i bilder/ eller galleri-navn)
    ('hva-bor-et-tilbud-pa-ventilasjon-inneholde', 'Hva bør et tilbud på ventilasjon inneholde?', 'Pris, hva som er med, tillegg og dokumentasjon. Dette bør du se etter før du sier ja.', 'prosjekt-09'),
    ('trenger-jeg-a-bytte-ventilasjonsanlegget', 'Trenger jeg å bytte ventilasjonsanlegget?', 'Ikke alltid. Slik finner du ut om service, oppgradering eller nytt anlegg er riktig for deg.', 'prosjekt-05'),
    ('hvordan-finner-jeg-ut-om-ventilasjonen-fungerer', 'Hvordan finner jeg ut om ventilasjonen fungerer?', 'Det du kan se og kjenne etter selv, og når det er lurt å få anlegget målt.', 'prosjekt-10'),
    ('hvorfor-rense-ventilasjonskanalene', 'Hvorfor rense ventilasjonskanalene?', 'Støv og smuss samler seg over tid. Dette skjer, og dette gjør kanalrensen.', 'for-kjokken'),
    ('hva-er-balansert-ventilasjon', 'Hva er balansert ventilasjon?', 'Frisk luft inn, brukt luft ut, og varmen tatt vare på. Kort forklart.', 'prosjekt-01'),
    ('hva-er-en-filteravtale', 'Hva er en filteravtale?', 'Jeg husker filterbyttet for deg. Dette er med, og dette koster det.', 'prosjekt-06'),
    ('hva-koster-kanalrens', 'Hva koster kanalrens?', 'Fast pris, hva som er med, og hva borettslag og sameier betaler.', 'etter-kjokken'),
    ('tegn-pa-at-ventilasjonen-trenger-service', 'Fem tegn på at ventilasjonsanlegget trenger service', 'Tung luft, dugg på vinduene eller et anlegg som bråker. Dette bør du se etter.', 'prosjekt-07'),
    ('slik-foregar-en-befaring', 'Slik foregår en gratis befaring', 'Hva jeg ser på, hva du får, og hvorfor det ikke koster noe.', 'prosjekt-03'),
]


def del_ord(t):
    """Myk bindestrek i lange sammensatte ord, så overskrifter ikke stikker ut på smale telefoner."""
    return re.sub(r'(?i)(ventilasjons)(?=[a-zæøå]{4,})(?!&shy;)', r'\1&shy;', t)


def fast(t):
    """Harde mellomrom i tall og priser, så de aldri deles over to linjer."""
    return re.sub(r'(\d) (\d)', '\\1&nbsp;\\2', re.sub(r'(\d) (kr|minutter)', '\\1&nbsp;\\2', t))


# ---------- Felles deler ----------

def hode(tittel, beskrivelse, sti, ld, forlast='', robots='index, follow'):
    kanon = DOMENE + sti
    return f'''<!DOCTYPE html>
<html lang="nb-NO">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
  <title>{esc(tittel)}</title>
  <meta name="description" content="{esc(beskrivelse)}">
  <meta name="robots" content="{robots}">
  <link rel="canonical" href="{kanon}">
  <link rel="icon" href="/favicon.png" type="image/png">
  <link rel="apple-touch-icon" href="/favicon.png">
  <link rel="sitemap" type="application/xml" href="/sitemap.xml">
  <meta property="og:title" content="{esc(tittel)}">
  <meta property="og:description" content="{esc(beskrivelse)}">
  <meta property="og:image" content="{DOMENE}/bilder/deling.jpg">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta property="og:url" content="{kanon}">
  <meta property="og:type" content="website">
  <meta property="og:locale" content="nb_NO">
  <meta property="og:site_name" content="Boska Ventilasjon">
  <meta name="twitter:card" content="summary_large_image">
  <script type="application/ld+json">{json.dumps(ld, ensure_ascii=False, separators=(',', ':'))}</script>
  <link rel="preload" href="/fonter/barlow-600.woff2" as="font" type="font/woff2" crossorigin>
{forlast}  <link rel="stylesheet" href="/side.css">
  <link rel="stylesheet" href="/chatbot-widget.css" media="print" onload="this.media='all'">
  <noscript><link rel="stylesheet" href="/chatbot-widget.css"></noscript>
</head>
<body>
<!--email_off-->
'''


def topp(aktiv=''):
    def a(sti, navn, klasse=''):
        cur = ' aria-current="page"' if sti.strip('/') == aktiv else ''
        k = f' class="{klasse}"' if klasse else ''
        return f'<a href="{sti}"{k}{cur}>{navn}</a>'
    under = '\n'.join(f'            {a("/" + s, n)}' for s, n in MENY) + '\n            <span class="meny-skille"></span>\n' + \
        '\n'.join(f'            {a("/" + s, n)}' for s, n in KUNDER)
    mm_tj = '\n'.join(f'          {a("/" + s, n)}' for s, n in MENY)
    mm_ku = '\n'.join(f'          {a("/" + s, n)}' for s, n in KUNDER)
    apen_tj = apen_ku = ''  # alltid lukket: seks valg og knappene synlige (gruppen man er i, er oransje)
    tj_aktiv = ' aria-current="true"' if aktiv in [s for s, _ in MENY + KUNDER] else ''
    art_aktiv = ' aria-current="page"' if aktiv.startswith('artikler') else ''
    return f'''
  <div class="infolinje">
    <div class="ramme infolinje-rad">
      <span>Ørsta · leverer på hele Sunnmøre</span>
      <span class="infolinje-kontakt"><a href="{TEL}">{TLF}</a><a href="mailto:{EPOST}">{EPOST}</a></span>
    </div>
  </div>
  <header class="topp">
    <div class="ramme topp-rad">
      <a href="/" class="topp-logo" aria-label="Boska Ventilasjon, til forsiden">
        <img src="/bilder/logo-topp.webp" alt="Boska Ventilasjon" width="304" height="108">
      </a>
      <nav class="topp-meny" aria-label="Hovedmeny">
        <div class="meny-gruppe">
          <a href="/#tjenester" class="meny-gruppe-lenke"{tj_aktiv}>Tjenester {NED}</a>
          <div class="meny-under">
{under}
          </div>
        </div>
        {a("/prosjekter", "Prosjekter")}
        <a href="/artikler"{art_aktiv}>Artikler</a>
        {a("/om-oss", "Om meg")}
        {a("/kontakt", "Kontakt")}
      </nav>
      <a href="{TEL}" class="knapp knapp-mork topp-ring" aria-label="Ring {TLF_RA}">{RING}<span>Ring {TLF}</span></a>
      <button type="button" class="meny-knapp" aria-expanded="false" aria-controls="mobilmeny" aria-label="Åpne meny"><span></span><span></span></button>
    </div>
    <nav class="mobilmeny" id="mobilmeny" aria-label="Meny">
      <div class="mm-innhold">
        <details class="mm-gruppe"{apen_tj}>
          <summary>Tjenester {NED}</summary>
          <div class="mm-under">
{mm_tj}
          </div>
        </details>
        <details class="mm-gruppe"{apen_ku}>
          <summary>Jeg leverer til {NED}</summary>
          <div class="mm-under">
{mm_ku}
          </div>
        </details>
        {a("/prosjekter", "Prosjekter", "mm-lenke")}
        <a href="/artikler" class="mm-lenke"{art_aktiv}>Artikler</a>
        {a("/om-oss", "Om meg", "mm-lenke")}
        {a("/kontakt", "Kontakt", "mm-lenke")}
        <div class="mm-knapper">
          <a href="/kontakt" class="knapp knapp-mork">Bestill gratis befaring {PIL}</a>
          <a href="{TEL}" class="knapp knapp-kant">{RING}Ring {TLF}</a>
        </div>
        <p class="mm-info">Ørsta · leverer på hele Sunnmøre<br><a href="mailto:{EPOST}">{EPOST}</a></p>
      </div>
    </nav>
  </header>
'''


def bunn(lysboks=False, mobillinje=True):
    """mobillinje: Ring og Bestill befaring fast nederst på mobil. Ikke på forsiden (Andreas 29. nov: «irriterende»)."""
    linje = f'''
  <div class="mobillinje">
    <a href="{TEL}">{RING}<span>Ring</span></a>
    <a href="/kontakt">Bestill befaring</a>
  </div>''' if mobillinje else ''
    tj = '\n'.join(f'          <a href="/{s}">{n}</a>' for s, n in MENY)
    kunder = '\n'.join(f'        <a href="/{s}">{n}</a>' for s, n in KUNDER)
    boks = '''
  <dialog class="lysboks" aria-label="Prosjektbilde">
    <img alt="">
    <button type="button" class="lb-lukk" aria-label="Lukk"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg></button>
    <button type="button" class="lb-forrige" aria-label="Forrige bilde"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 6l-6 6 6 6"/></svg></button>
    <button type="button" class="lb-neste" aria-label="Neste bilde"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 6l6 6-6 6"/></svg></button>
  </dialog>''' if lysboks else ''
    return f'''
  <footer class="bunn">
    <div class="bunn-banner">
      <img class="bunn-logo" src="/bilder/logo-svart.webp" alt="Boska Ventilasjon" width="640" height="231" loading="lazy" decoding="async">
      <p class="bunn-ord">Din lokale ventilasjons&shy;partner på Sunnmøre</p>
    </div>
    <div class="ramme bunn-spalter">
      <div>
        <h2>Kontakt</h2>
        <a href="{TEL}" class="bunn-tlf">{TLF}</a>
        <a href="mailto:{EPOST}">{EPOST}</a>
        <p>Ørsta, Møre og Romsdal</p>
        <p>Mandag til fredag <span class="nb">07.00 til 16.00</span></p>
      </div>
      <div>
        <h2>Tjenester</h2>
{tj}
      </div>
      <div>
        <h2>Jeg leverer til</h2>
{kunder}
      </div>
      <div>
        <h2>Boska Ventilasjon</h2>
        <a href="/prosjekter">Prosjekter</a>
        <a href="/artikler">Artikler</a>
        <a href="/om-oss">Om meg</a>
        <a href="/kontakt">Kontakt</a>
        <a href="/personvern">Personvern</a>
      </div>
    </div>
    <div class="bunn-linje">
      <div class="ramme bunn-linje-rad">
        <span>© 2026 Boska Ventilasjon · Org.nr. 934&nbsp;122&nbsp;615</span>
        <span class="bunn-kreditt">Utviklet av <a href="https://indexdevelopment.no/" target="_blank" rel="noopener"><img src="/bilder/index-dev.svg" width="26" height="26" alt="" loading="lazy" decoding="async">index dev.</a></span>
      </div>
    </div>
  </footer>
{linje}
{boks}
  <script src="/side.js" defer></script>
  <script src="/chatbot-widget.js" defer></script>
<!--/email_off-->
</body>
</html>
'''


def bilde(navn, alt, sizes, klasse='', lat=True, straks=False, fokus=None):
    """Galleribilde i to bredder (600 og 1600/full)."""
    lz = '' if straks else ' loading="lazy"'
    pri = ' fetchpriority="high"' if straks else ''
    from PIL import Image
    b1 = Image.open(os.path.join(ROT, 'bilder', 'galleri', f'{navn}-liten.webp')).size
    b2 = Image.open(os.path.join(ROT, 'bilder', 'galleri', f'{navn}-stor.webp')).size
    k = f' class="{klasse}"' if klasse else ''
    return (f'<img{k} src="/bilder/galleri/{navn}-liten.webp" srcset="/bilder/galleri/{navn}-liten.webp {b1[0]}w, '
            f'/bilder/galleri/{navn}-stor.webp {b2[0]}w" sizes="{sizes}" width="{b2[0]}" height="{b2[1]}" alt="{esc(alt)}"{lz}{pri} decoding="async"' + (f' style="object-position:{fokus}"' if fokus else '') + '>')


def knapper(lys=False):
    k2 = 'knapp-kant-lys' if lys else 'knapp-kant'
    k1 = 'knapp-lys' if lys else 'knapp-mork'
    return (f'<div class="knapper"><a href="/kontakt" class="knapp {k1}">Bestill gratis befaring {PIL}</a>'
            f'<a href="{TEL}" class="knapp {k2}">{RING}<span>Ring {TLF}</span></a></div>')


def sporsmal(par, tittel='Vanlige spørsmål', midt=True):
    rader = '\n'.join(f'          <details><summary>{esc(q)}</summary><p>{fast(a)}</p></details>' for q, a in par)
    return f'''
    <section class="sporsmal" id="sporsmal" aria-labelledby="sp-tittel">
      <div class="ramme ramme-smal">
        <h2 id="sp-tittel"{' class="midt"' if midt else ''}>{tittel}</h2>
        <div class="sp-liste">
{rader}
        </div>
      </div>
    </section>'''


def befaring_del(bildenavn='prosjekt-09'):
    return f'''
    <section class="befaring" aria-labelledby="befaring-tittel">
      <div class="ramme befaring-rad">
        <div class="befaring-tekst">
          <h2 id="befaring-tittel">Gratis og uforpliktende befaring</h2>
          <p>Jeg kommer ut og ser på jobben. Du får en ærlig vurdering og et tydelig tilbud uten overraskelser. Så bestemmer du selv.</p>
          <ol class="steg">
            <li><strong>Du tar kontakt</strong><span>Ring, send e-post eller bruk skjemaet. Jeg finner en tid som passer deg.</span></li>
            <li><strong>Jeg kommer på befaring</strong><span>Jeg ser på bygget og anlegget, og hører hva du trenger.</span></li>
            <li><strong>Du får et tydelig tilbud</strong><span>Ingen skjulte kostnader. Du får tilbudet fra meg, og det er jeg som gjør jobben.</span></li>
          </ol>
          <a href="/kontakt" class="knapp knapp-mork">Bestill gratis befaring {PIL}</a>
        </div>
        <div class="befaring-bilde">
          {bilde(bildenavn, 'Ventilasjonskanaler montert av Boska Ventilasjon', '(max-width: 960px) 92vw, 560px')}
        </div>
      </div>
    </section>'''


def kontakt_del(tittel='Bestill gratis befaring', h='h2'):
    return f'''
    <section class="kontakt" id="kontakt" aria-labelledby="kontakt-tittel">
      <div class="ramme kontakt-rad">
        <div class="kontakt-info">
          <{h} id="kontakt-tittel">{tittel}</{h}>
          <p>Fortell kort hva det gjelder, så tar jeg kontakt. Jeg svarer som regel samme dag.</p>
          <a href="{TEL}" class="kontakt-tlf">{TLF}</a>
          <dl class="kontakt-liste">
            <div><dt>E-post</dt><dd><a href="mailto:{EPOST}">{EPOST}</a></dd></div>
            <div><dt>Område</dt><dd>Ørsta og hele Sunnmøre</dd></div>
            <div><dt>Åpningstider</dt><dd>Mandag til fredag <span class="nb">07.00 til 16.00</span></dd></div>
            <div><dt>Org.nr.</dt><dd>934&nbsp;122&nbsp;615</dd></div>
          </dl>
          <!-- Facebook og Instagram: sett href og fjern hidden når lenkene kommer fra Tommy -->
          <div class="sosiale" hidden>
            <a href="#" class="sosial" aria-label="Boska Ventilasjon på Facebook"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M14 8h3V4h-3a4 4 0 0 0-4 4v2H8v4h2v6h4v-6h3l1-4h-4V8z"/></svg></a>
            <a href="#" class="sosial" aria-label="Boska Ventilasjon på Instagram"><svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r="1"/></svg></a>
          </div>
          <div class="kart">
            <iframe src="https://www.google.com/maps?q=%C3%98rsta&amp;z=10&amp;output=embed" title="Kart over Ørsta" loading="lazy" referrerpolicy="no-referrer-when-downgrade"></iframe>
          </div>
        </div>
        <form class="skjema" id="skjema" novalidate>
          <input type="hidden" name="subject" value="Ny henvendelse fra nettsiden til Boska Ventilasjon">
          <input type="checkbox" name="botcheck" class="skjult" tabindex="-1" autocomplete="off" aria-hidden="true">
          <div class="felt-rad">
            <label class="felt"><span>Navn</span><input type="text" name="navn" required autocomplete="name"></label>
            <label class="felt"><span>Telefon</span><input type="tel" name="telefon" required autocomplete="tel" inputmode="tel"></label>
          </div>
          <label class="felt"><span>E-post</span><input type="email" name="epost" autocomplete="email"></label>
          <div class="felt-rad">
            <label class="felt"><span>Hva gjelder det?</span>
              <select name="tjeneste">
                <option value="Befaring">Gratis befaring</option>
                <option value="Nytt anlegg">Nytt ventilasjonsanlegg</option>
                <option value="Oppgradering">Oppgradering eller utskifting</option>
                <option value="Service">Service, vedlikehold eller feilsøking</option>
                <option value="Kanalrens">Kanalrens</option>
                <option value="Filteravtale">Filteravtale</option>
                <option value="Annet">Annet</option>
              </select>
            </label>
            <label class="felt"><span>Hvor er jobben?</span><input type="text" name="sted" autocomplete="address-level2" placeholder="For eksempel Volda"></label>
          </div>
          <label class="felt"><span>Melding</span><textarea name="melding" rows="4" placeholder="Fortell kort hva du trenger hjelp med"></textarea></label>
          <button type="submit" class="knapp knapp-mork knapp-full">Send henvendelse</button>
          <p class="skjema-status" role="status" aria-live="polite"></p>
          <p class="skjema-merk">Jeg bruker opplysningene bare til å svare deg. Les mer i <a href="/personvern">personvernerklæringen</a>.</p>
        </form>
        <div class="skjema-takk" hidden tabindex="-1" role="status">
          <img src="/bilder/tommy-ansikt.webp" width="240" height="240" alt="" loading="lazy" decoding="async">
          <h3 class="takk-tittel">Takk for henvendelsen!</h3>
          <p>Jeg har fått meldingen din, og tar kontakt så snart jeg kan. Vanligvis samme dag.</p>
          <p class="takk-haster">Haster det? Ring meg på <a href="{TEL}">941&nbsp;68&nbsp;653</a>.</p>
          <p class="takk-hilsen">Tommy Boska</p>
          <button type="button" class="knapp knapp-kant takk-ny">Send en ny henvendelse</button>
        </div>
      </div>
    </section>'''


def andre_tjenester(unntatt):
    kort = []
    for s, kn, ln, b, t in TJENESTER:
        if s == unntatt:
            continue
        kort.append(f'<a href="/{s}" class="liten-tj"><strong>{kn}</strong><span>{t}</span><em>Les mer {PIL}</em></a>')
    if unntatt != 'befaring':
        kort.append(f'<a href="/befaring" class="liten-tj"><strong>Gratis befaring</strong><span>Jeg ser på jobben og gir deg et tydelig tilbud. Det koster ingenting.</span><em>Les mer {PIL}</em></a>')
    return f'''
    <section class="andre" aria-labelledby="andre-tittel">
      <div class="ramme">
        <h2 id="andre-tittel">Andre tjenester</h2>
        <div class="andre-rad">
          {''.join(kort)}
        </div>
      </div>
    </section>'''


def side_topp(sti_navn, h1, ingress, bildehtml):
    return f'''
    <section class="side-topp">
      <div class="ramme side-topp-rad">
        <div class="side-topp-tekst">
          <nav class="sti" aria-label="Brødsmuler"><a href="/">Forside</a><span aria-hidden="true">/</span><span aria-current="page">{sti_navn}</span></nav>
          <h1>{del_ord(h1)}</h1>
          <p class="ingress">{fast(ingress)}</p>
          {knapper()}
        </div>
        <div class="side-topp-bilde">{bildehtml}</div>
      </div>
    </section>'''


def punkter(tittel, intro, liste, id_=''):
    li = '\n'.join(f'          <li>{fast(x)}</li>' for x in liste)
    i = f' id="{id_}"' if id_ else ''
    return f'''
    <section class="punkter"{i}>
      <div class="ramme punkter-rad">
        <div class="punkter-tekst"><h2>{tittel}</h2>{f"<p>{fast(intro)}</p>" if intro else ""}</div>
        <ul class="hake-liste">
{li}
        </ul>
      </div>
    </section>'''


def tekstdel(tittel, avsnitt, flate=False):
    p = ''.join(f'<p>{fast(x)}</p>' for x in avsnitt)
    return f'''
    <section class="tekstdel{' flate' if flate else ''}">
      <div class="ramme ramme-smal">
        <h2>{tittel}</h2>
        {p}
      </div>
    </section>'''


def prisliste(rader, tittel='Faste priser', intro='', merk='Alle priser er inkl. mva. Ved ferje eller reisevei over 30 minutter kommer 490 kr i tillegg.'):
    r = '\n'.join(f'''          <div><dt>{n}<span>{fast(d)}</span></dt><dd>{fast(p)}<span>{e}</span></dd></div>''' for n, d, p, e in rader)
    return f'''
    <section class="priser" id="priser" aria-labelledby="priser-tittel">
      <div class="ramme priser-rad">
        <div class="priser-tekst">
          <h2 id="priser-tittel">{tittel}</h2>
          {f"<p>{fast(intro)}</p>" if intro else ""}
          <p class="priser-merk">{fast(merk)}</p>
        </div>
        <dl class="prisliste">
{r}
        </dl>
      </div>
    </section>'''


TOMMY_BILDE = ('<picture><source srcset="/bilder/tommy.avif" type="image/avif"><img src="/bilder/tommy.webp" width="560" height="700" '
               'alt="Tommy Boska, daglig leder i Boska Ventilasjon" fetchpriority="high" decoding="async"></picture>')

ANMELDELSER = [
    ('Veldig fornøgde med installasjon av balansert ventilasjonsanlegg, samt god service og oppfølging. Ein veldig godt utført jobb av Tommy Boska. Anbefalast!', 'Ingvild Klokk'),
    ('Er veldig fornøyd med detaljene og kvaliteten som legges i arbeidet.', 'Edvard Leira'),
    ('Dyktig, ordentlig og hyggelig kar, om du trenge kvalitetsarbeid med god pris og service he du komt til riktig plass!', 'Are Sætre'),
]


def anmeldelser():
    """De tre Google-anmeldelsene, stille ved siden av hverandre. Ikke rullebånd:
    med bare tre anmeldelser ser det ut som vi later som det er flere (Andreas 28. nov)."""
    stjerne = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2.6l2.9 6 6.6.8-4.9 4.6 1.3 6.5L12 17.3l-5.9 3.2 1.3-6.5-4.9-4.6 6.6-.8z"/></svg>'
    stjerner = f'<p class="anm-stjerner" role="img" aria-label="5 av 5 stjerner">{stjerne * 5}</p>'
    kort = ''.join(f'<figure class="anm">{stjerner}<blockquote>{t}</blockquote><figcaption>{n}<span>Google-anmeldelse</span></figcaption></figure>'
                   for t, n in ANMELDELSER)
    return f"""
    <section class="anmeldelser" aria-labelledby="anm-tittel">
      <div class="ramme">
        <h2 id="anm-tittel">Hva kundene sier</h2>
        <div class="anm-rad">{kort}</div>
      </div>
    </section>"""


ORG = {
    '@type': 'HVACBusiness', '@id': DOMENE + '/#bedrift', 'name': 'Boska Ventilasjon',
    'slogan': 'Din lokale ventilasjonspartner på Sunnmøre',
    'description': 'Ventilasjon i Ørsta og på hele Sunnmøre: levering og montering av ventilasjonsanlegg, oppgradering og utskifting, service, vedlikehold, feilsøking og kanalrens. For private boliger, offentlige bygg, næringsbygg og industri. Gratis og uforpliktende befaring.',
    'url': DOMENE + '/', 'telephone': '+4794168653', 'email': EPOST, 'logo': DOMENE + '/bilder/logo.png',
    'image': [DOMENE + '/bilder/deling.jpg', DOMENE + '/bilder/tommy.webp'],
    'identifier': {'@type': 'PropertyValue', 'propertyID': 'Organisasjonsnummer', 'value': '934122615'},
    'address': {'@type': 'PostalAddress', 'addressLocality': 'Ørsta', 'postalCode': '6156', 'addressRegion': 'Møre og Romsdal', 'addressCountry': 'NO'},
    'geo': {'@type': 'GeoCoordinates', 'latitude': 62.18, 'longitude': 6.14},
    'areaServed': [{'@type': 'City', 'name': 'Ørsta'}, {'@type': 'AdministrativeArea', 'name': 'Sunnmøre'}],
    'founder': {'@type': 'Person', 'name': 'Tommy Boska'},
    'employee': {'@type': 'Person', 'name': 'Tommy Boska', 'jobTitle': 'Daglig leder'},
    'knowsAbout': ['Ventilasjon', 'Balansert ventilasjon', 'Montering av ventilasjonsanlegg', 'Oppgradering av ventilasjonsanlegg', 'Service og vedlikehold', 'Feilsøking', 'Kanalrens', 'Innregulering', 'Filterbytte'],
    'openingHoursSpecification': {'@type': 'OpeningHoursSpecification', 'dayOfWeek': ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday'], 'opens': '07:00', 'closes': '16:00'},
    'priceRange': '990–3990 kr',
    'hasOfferCatalog': {'@type': 'OfferCatalog', 'name': 'Tjenester', 'itemListElement': [
        {'@type': 'Offer', 'itemOffered': {'@type': 'Service', 'name': ln, 'url': f'{DOMENE}/{s}'}} for s, kn, ln, b, t in TJENESTER] + [
        {'@type': 'Offer', 'itemOffered': {'@type': 'Service', 'name': 'Gratis og uforpliktende befaring', 'url': f'{DOMENE}/befaring'}, 'price': '0', 'priceCurrency': 'NOK'}]},
}


def ld_side(sti, navn, tjeneste=None, faq=None):
    g = [{'@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': 1, 'name': 'Forside', 'item': DOMENE + '/'},
        {'@type': 'ListItem', 'position': 2, 'name': navn, 'item': DOMENE + sti}]}]
    if tjeneste:
        g.append({'@type': 'Service', 'name': tjeneste, 'serviceType': tjeneste, 'url': DOMENE + sti,
                  'provider': {'@id': DOMENE + '/#bedrift'},
                  'areaServed': [{'@type': 'City', 'name': 'Ørsta'}, {'@type': 'AdministrativeArea', 'name': 'Sunnmøre'}]})
    if faq:
        g.append(faq_ld(faq, sti))
    g.append(ORG)
    return {'@context': 'https://schema.org', '@graph': g}


def faq_ld(par, sti):
    return {'@type': 'FAQPage', '@id': DOMENE + sti + '#sporsmal', 'mainEntity': [
        {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': re.sub('<[^>]+>', '', a)}} for q, a in par]}


def skriv(fil, innhold):
    sti = os.path.join(ROT, fil)
    gammel = open(sti, encoding='utf-8').read() if os.path.exists(sti) else ''
    # Behold galleriet som galleri.py har skrevet inn
    m = re.search(r'(<!-- GALLERI:START[^>]*-->)(.*?)(\s*<!-- GALLERI:SLUTT -->)', gammel, re.S)
    if m:
        innhold = re.sub(r'(<!-- GALLERI:START[^>]*-->)(.*?)(\s*<!-- GALLERI:SLUTT -->)',
                         lambda n: n.group(1) + m.group(2) + n.group(3), innhold, count=1, flags=re.S)
    open(sti, 'w', encoding='utf-8').write(innhold)
    print('skrev', fil)


SIDER = []   # (sti, prioritet) til sitemap

# ---------- Forsiden ----------

FAQ_FORSIDE = [
    ('Hvilke områder dekker du?', 'Jeg holder til i Ørsta og leverer på hele Sunnmøre.'),
    ('Koster befaringen noe?', 'Nei. Befaringen er gratis og uforpliktende. Du får et tydelig tilbud, og så bestemmer du selv.'),
    ('Hvem leverer du til?', 'Private boliger, offentlige bygg, næringsbygg og industri.'),
    ('Gjør du noe med eldre anlegg?', 'Ja. Jeg oppgraderer og bytter ut eksisterende ventilasjonsanlegg, og jeg tar service, vedlikehold og feilsøking.'),
    ('Hva koster kanalrens?', 'Kanalrens med innregulering koster 3 990 kr per bolig inkl. mva. I borettslag og sameier er prisen 3 490 kr per bolig når flere bestiller sammen. Ved ferje eller reisevei over 30 minutter kommer 490 kr i tillegg.'),
    ('Hvor raskt svarer du?', f'Jeg svarer som regel samme dag. Haster det, ring <a href="{TEL}">{TLF}</a>.'),
]


FOKUS = {   # hvor i bildet motivet er, så beskjæringen viser ventilasjonen
    'prosjekt-01': '50% 55%', 'prosjekt-02': '50% 55%', 'prosjekt-03': '50% 62%', 'prosjekt-04': '55% 45%',
    'prosjekt-05': '50% 45%', 'prosjekt-06': '50% 45%', 'prosjekt-07': '40% 14%', 'prosjekt-08': '50% 40%',
    'prosjekt-09': '50% 50%', 'prosjekt-10': '50% 55%', 'for-kjokken': '45% 50%', 'etter-kjokken': '50% 50%',
}


def artikkelkort(slug, tittel, utdrag, bildenavn):
    if bildenavn.startswith('prosjekt-'):
        bh = bilde(bildenavn, '', '(max-width: 900px) 92vw, 380px', fokus=FOKUS.get(bildenavn))
    else:
        bh = f'<img src="/bilder/{bildenavn}.webp" width="680" height="510" alt="" loading="lazy" decoding="async" style="object-position:{FOKUS.get(bildenavn, "50% 50%")}">'
    return (f'<a href="/artikler/{slug}" class="art-kort"><span class="art-bilde">{bh}<span class="bilde-merke"><img src="/bilder/logo-topp.webp" alt="" width="304" height="108" loading="lazy" decoding="async"></span></span>'
            f'<strong>{del_ord(tittel)}</strong><span class="art-utdrag">{utdrag}</span><em>Les artikkelen {PIL}</em></a>')


INTRO = """
  <div class="intro" aria-hidden="true">
    <div class="intro-logo">
      <img class="intro-navn" src="/bilder/logo-navn.webp" alt="" width="640" height="231" decoding="async" fetchpriority="low">
      <img class="intro-vifte" src="/bilder/vifte.webp" alt="" width="560" height="560" decoding="async" fetchpriority="low">
    </div>
  </div>
"""


def for_etter_glider(klasse='', straks=False):
    """Før- og etterbildene fra kanalrensen, oppå hverandre. Man drar (eller bruker piltastene) for å sammenligne."""
    lz = '' if straks else ' loading="lazy"'
    return f"""<div class="glider {klasse}" style="--pos:50%">
          <img src="/bilder/for-kjokken.webp" width="680" height="510" alt="Kanalen før rens: støv og smuss på innsiden"{lz} decoding="async">
          <div class="glider-etter"><img src="/bilder/etter-kjokken.webp" width="680" height="510" alt="Samme kanal etter rens"{lz} decoding="async"></div>
          <span class="glider-merke glider-for">Før</span><span class="glider-merke glider-etter-merke">Etter</span>
          <span class="glider-strek" aria-hidden="true"><span class="glider-hank"><svg viewBox="0 0 24 24"><path d="M9 6l-6 6 6 6M15 6l6 6-6 6"/></svg></span></span>
          <input type="range" min="0" max="100" value="50" aria-label="Dra for å sammenligne før og etter kanalrens">
        </div>"""


LUFT_SPORSMAL = [
    # (spørsmål, kort navn i resultatet, hva et ja kan bety: fra artikkelen «Fem tegn», ikonsti)
    ('Føles luften tung eller innestengt?', 'Tung luft',
     'Kan bety at du ikke får nok frisk luft inn.',
     'M3 8h10a3 3 0 1 0-3-3M3 12h14a3 3 0 1 1-3 3M3 16h7'),
    ('Blir det dugg på innsiden av vinduene?', 'Dugg på vinduene',
     'Kan bety at fuktig luft ikke kommer seg ut slik den skal.',
     'M12 3c3.6 4.6 6 7.7 6 11a6 6 0 0 1-12 0c0-3.3 2.4-6.4 6-11z'),
    ('Blir lukt hengende igjen etter matlaging eller dusjing?', 'Lukt som blir hengende',
     'Kan bety at avtrekket ikke gjør jobben.',
     'M8 3.5c-1.3 1.6 1.3 2.6 0 4.2M12 3.5c-1.3 1.6 1.3 2.6 0 4.2M16 3.5c-1.3 1.6 1.3 2.6 0 4.2M4 11h16M6 11v5a4 4 0 0 0 4 4h4a4 4 0 0 0 4-4v-5'),
    ('Bråker anlegget mer enn før?', 'Mer støy enn før',
     'Nye lyder eller mer støy enn vanlig er et tegn på at noe bør ses på.',
     'M4 10v4M8 7v10M12 4v16M16 7v10M20 10v4'),
    ('Er du usikker på når filteret sist ble byttet?', 'Usikker på filteret',
     'Filtrene tettes over tid, og da må anlegget jobbe hardere. Med en filteravtale minner jeg deg på det.',
     'M4 4h16v16H4zM4 9.3h16M4 14.6h16M9.3 4v16M14.6 4v16'),
]


def luftsjekk():
    """Mobil først: ett spørsmål om gangen, store knapper, fremdrift og et resultat med måler (side.js).
    Uten JavaScript står alle spørsmålene i en liste."""
    n = len(LUFT_SPORSMAL)
    rader = ''.join(
        f'<li class="ls-sp" data-navn="{navn}" data-hva="{hva}">'
        f'<span class="ls-ikon" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="{ikon}"/></svg></span>'
        f'<p class="ls-q"><span class="skjult">Spørsmål {i} av {n}: </span>{q}</p>'
        f'<span class="ls-valg"><button type="button" data-svar="ja" aria-pressed="false">Ja</button>'
        f'<button type="button" data-svar="nei" aria-pressed="false">Nei</button></span></li>'
        for i, (q, navn, hva, ikon) in enumerate(LUFT_SPORSMAL, 1))
    strek = '<i></i>' * n
    return f"""<div class="luftsjekk" id="luftsjekk">
          <div class="ls-hode">
            <p class="ls-tittel">Luftsjekken</p>
            <button type="button" class="ls-tilbake" hidden><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M19 12H5M11 6l-6 6 6 6"/></svg>Forrige</button>
          </div>
          <p class="ls-ingress">Fem raske spørsmål om ventilasjonen der du bor eller jobber. Trykk ja eller nei.</p>
          <div class="ls-fremdrift" aria-hidden="true">{strek}</div>
          <ol class="ls-liste" aria-live="polite">{rader}</ol>
          <div class="ls-resultat" hidden tabindex="-1">
            <div class="ls-maler" aria-hidden="true"><span class="ls-skala"><i></i><i></i><i></i></span><span class="ls-merke"></span></div>
            <p class="ls-soner" aria-hidden="true"><span>Bra</span><span>Bør sjekkes</span><span>Bør ses på</span></p>
            <p class="ls-dom"></p>
            <p class="ls-tekst"></p>
            <ul class="ls-funn"></ul>
            <div class="ls-knapper">
              <a href="#kontakt" class="knapp knapp-mork ls-befaring">Bestill gratis befaring {PIL}</a>
              <a href="{TEL}" class="knapp ls-ring">{RING}Ring 941 68 653</a>
            </div>
            <button type="button" class="ls-igjen">Ta sjekken på nytt</button>
          </div>
        </div>"""


def forside():
    ld = {'@context': 'https://schema.org', '@graph': [ORG,
          {'@type': 'WebSite', '@id': DOMENE + '/#nettsted', 'url': DOMENE + '/', 'name': 'Boska Ventilasjon', 'inLanguage': 'nb-NO', 'publisher': {'@id': DOMENE + '/#bedrift'}},
          faq_ld(FAQ_FORSIDE, '/')]}
    forlast = ('  <link rel="preload" as="image" type="image/avif" imagesrcset="/bilder/fjell-900.avif 900w, /bilder/fjell-1600.avif 1600w, '
               '/bilder/fjell-2400.avif 2400w" imagesizes="100vw" fetchpriority="high">\n')
    forlast += ('  <script>(function(){var d=document.documentElement;try{if(sessionStorage.getItem("bv-intro")||matchMedia("(prefers-reduced-motion: reduce)").matches){d.classList.add("uten-intro")}else{sessionStorage.setItem("bv-intro","1")}}catch(e){d.classList.add("uten-intro")}})();</script>\n')
    kort = []
    for s, kn, ln, b, t in TJENESTER:
        if b:
            bh = bilde(b, '', '(max-width: 760px) 92vw, 560px')
        else:
            bh = ('<span class="for-etter"><span><img src="/bilder/for-kjokken.webp" width="680" height="510" alt="" loading="lazy" decoding="async"><em>Før</em></span>'
                  '<span><img src="/bilder/etter-kjokken.webp" width="680" height="510" alt="" loading="lazy" decoding="async"><em>Etter</em></span></span>')
        kort.append(f'''
          <article class="tj-kort">
            <a href="/{s}" class="tj-bilde" tabindex="-1" aria-hidden="true">{bh}</a>
            <h3><a href="/{s}">{ln if s != 'service' else 'Service, vedlikehold og feilsøking'}</a></h3>
            <p>{t}</p>
            <a href="/{s}" class="knapp knapp-kant knapp-liten">Les mer<span class="skjult"> om {kn.lower()}</span> {PIL}</a>
          </article>''')
    tj_lenker = ''.join(f'<li><a href="/{s}">{ln} {PIL}</a></li>' for s, kn, ln, b, t in TJENESTER) + f'<li><a href="/befaring">Gratis og uforpliktende befaring {PIL}</a></li>'
    art = ''.join(artikkelkort(*x) for x in ARTIKLER[:3])
    main = f"""
  <main id="innhold">
    <section class="helt" aria-labelledby="helt-tittel">
      <picture class="helt-bilde">
        <source type="image/avif" srcset="/bilder/fjell-900.avif 900w, /bilder/fjell-1600.avif 1600w, /bilder/fjell-2400.avif 2400w" sizes="100vw">
        <img src="/bilder/fjell-1600.webp" srcset="/bilder/fjell-900.webp 900w, /bilder/fjell-1600.webp 1600w, /bilder/fjell-2400.webp 2400w" sizes="100vw"
             width="2400" height="1200" alt="Fjellene ved Standaleidet i Ørsta" fetchpriority="high" decoding="async">
      </picture>
      <div class="ramme helt-tekst">
        <p class="helt-sted">Din lokale ventilasjonspartner på Sunnmøre</p>
        <h1 id="helt-tittel">Ventilasjon i Ørsta og på Sunnmøre</h1>
        <p class="helt-ingress">Jeg leverer og monterer ventilasjonsanlegg, oppgraderer gamle anlegg og tar service og kanalrens. For private boliger, offentlige bygg, næringsbygg og industri.</p>
        {knapper(lys=True)}
      </div>
    </section>

    <section class="innledning" aria-labelledby="innledning-tittel">
      <div class="ramme innledning-rad">
        <div>
          <h2>Tjenester</h2>
          <ul class="pil-liste">{tj_lenker}</ul>
        </div>
        <div class="innledning-tekst">
          <h2 id="innledning-tittel">Ventilasjon for boliger, bygg og industri på hele Sunnmøre</h2>
          <p>Boska Ventilasjon holder til i Ørsta og driver bare med ventilasjon. Jeg leverer og monterer <a href="/ventilasjonsanlegg" class="tekst-lenke">nye ventilasjonsanlegg</a>, <a href="/oppgradering" class="tekst-lenke">oppgraderer og bytter ut gamle anlegg</a>, og tar <a href="/service" class="tekst-lenke">service, vedlikehold og feilsøking</a>.</p>
          <p>Jeg jobber for <a href="/privat" class="tekst-lenke">private boliger</a>, <a href="/borettslag" class="tekst-lenke">borettslag og sameier</a>, og <a href="/naering" class="tekst-lenke">næringsbygg, offentlige bygg og industri</a>. <a href="/kanalrens" class="tekst-lenke">Kanalrens</a> har fast pris. Alt annet gir jeg pris på etter en gratis befaring.</p>
          {knapper()}
        </div>
      </div>
    </section>

    <section class="inneklima" aria-labelledby="inneklima-tittel">
      <div class="ramme inneklima-rad">
        <div class="inneklima-tekst">
          <h2 id="inneklima-tittel">Hvordan er luften hos deg?</h2>
          <p>Ta luftsjekken: fem raske spørsmål om ventilasjonen der du bor eller jobber. Du får et ærlig råd med en gang.</p>
          <p>Et godt ventilasjonsanlegg gir bedre inneklima, lavere energibruk og mer komfort i hverdagen.</p>
          <p>Over tid samler støv og smuss seg i kanalene, og filtrene tettes. Da må anlegget jobbe hardere, og luften blir dårligere. Service, filterbytte og kanalrens holder anlegget i god stand.</p>
          <a href="/artikler/tegn-pa-at-ventilasjonen-trenger-service" class="knapp knapp-kant">Fem tegn på at anlegget trenger service {PIL}</a>
        </div>
        {luftsjekk()}
      </div>
    </section>

    <section class="tjenester" id="tjenester" aria-labelledby="tjenester-tittel">
      <div class="ramme">
        <div class="seksjon-topp">
          <h2 id="tjenester-tittel">Det jeg kan hjelpe med</h2>
          <p>Fra nytt anlegg til service på det du har.</p>
        </div>
        <div class="tj-rutenett">{''.join(kort)}
        </div>
      </div>
    </section>

    <section class="forskjell" aria-labelledby="forskjell-tittel">
      <div class="ramme forskjell-rad">
        <div class="forskjell-tekst">
          <h2 id="forskjell-tittel">Se forskjellen</h2>
          <p>Slik så kanalen i et kjøkkenavtrekk ut før og etter kanalrens. Dra i bildet for å sammenligne.</p>
          <p>Etter hver kanalrens får du før- og etterbilder og en rapport, så du ser selv hva som er gjort.</p>
          <a href="/kanalrens" class="knapp knapp-kant">Les om kanalrens {PIL}</a>
        </div>
        {for_etter_glider()}
      </div>
    </section>


    <section class="utsagn" aria-labelledby="utsagn-tittel">
      <div class="ramme">
        <h2 id="utsagn-tittel" class="utsagn-tekst">Du snakker med meg fra første befaring til ferdig arbeid.</h2>
        <p class="utsagn-ingress">Jeg driver Boska Ventilasjon alene. Du får tilbudet fra meg, og det er jeg som gjør jobben. Det jeg står for, er kvalitet, trygghet og forutsigbarhet: et tydelig tilbud uten overraskelser, god kommunikasjon og tett, personlig oppfølging. Det viktigste for meg er at du er fornøyd med både resultatet og opplevelsen.</p>
        <div class="utsagn-bunn">
          <p class="utsagn-navn"><img src="/bilder/tommy-ansikt.webp" width="240" height="240" alt="" loading="lazy" decoding="async"><span>Tommy Boska<em>Daglig leder</em></span></p>
          <ul class="leverer"><li>Private boliger</li><li>Offentlige bygg</li><li>Næringsbygg</li><li>Industri</li></ul>
        </div>
      </div>
    </section>
{befaring_del('prosjekt-09')}

    <section class="prosjekter" aria-labelledby="prosjekter-tittel">
      <div class="ramme seksjon-topp">
        <h2 id="prosjekter-tittel">Prosjekter</h2>
        <div class="rad-knapper"><a href="/prosjekter" class="lenke-pil">Se alle prosjektene {PIL}</a>
          <button type="button" class="rad-pil" data-rad="-1" aria-label="Forrige bilder"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 6l-6 6 6 6"/></svg></button>
          <button type="button" class="rad-pil" data-rad="1" aria-label="Neste bilder"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 6l6 6-6 6"/></svg></button></div>
      </div>
      <div class="galleri-rad">
        <!-- GALLERI:START antall=8 (lages av verktoy/galleri.py fra mappa prosjekter/, ikke rediger for hånd) -->
        <!-- GALLERI:SLUTT -->
      </div>
    </section>
{anmeldelser()}

    <section class="artikler" aria-labelledby="artikler-tittel">
      <div class="ramme">
        <div class="seksjon-topp">
          <h2 id="artikler-tittel">Artikler og råd</h2>
          <a href="/artikler" class="lenke-pil">Se alle artiklene {PIL}</a>
        </div>
        <div class="art-rad">{art}</div>
      </div>
    </section>
{sporsmal(FAQ_FORSIDE)}
{kontakt_del()}
  </main>
"""
    skriv('index.html', hode('Ventilasjon i Ørsta og på Sunnmøre | Boska Ventilasjon',
                             'Boska Ventilasjon i Ørsta leverer og monterer ventilasjonsanlegg, oppgraderer gamle anlegg og tar service og kanalrens på hele Sunnmøre. Gratis befaring. Ring 941 68 653.',
                             '/', ld, forlast) + INTRO + topp() + main + bunn(lysboks=True, mobillinje=False))
    SIDER.append(('/', '1.0'))


# ---------- Tjenestesidene ----------

def tjenesteside(slug, sti_navn, tittel, beskrivelse, h1, ingress, toppbilde, deler, faq, tjeneste):
    if toppbilde == 'for-etter':
        bh = for_etter_glider('glider-hoy', straks=True)
    elif toppbilde == 'tommy':
        bh = '<picture><source srcset="/bilder/tommy.avif" type="image/avif"><img src="/bilder/tommy.webp" width="560" height="700" alt="Tommy Boska, daglig leder i Boska Ventilasjon" fetchpriority="high" decoding="async"></picture>'
    else:
        bh = bilde(toppbilde, 'Ventilasjonsarbeid utført av Boska Ventilasjon', '(max-width: 900px) 92vw, 520px', straks=True)
    main = '\n  <main id="innhold">' + side_topp(sti_navn, h1, ingress, bh) + ''.join(deler)
    if faq:
        main += sporsmal(faq)
    if tjeneste:
        main += andre_tjenester(slug)
    main += kontakt_del() + '\n  </main>\n'
    sti = '/' + slug
    skriv(slug + '.html', hode(tittel, beskrivelse, sti, ld_side(sti, sti_navn, tjeneste, faq)) + topp(slug) + main + bunn(lysboks=False))
    SIDER.append((sti, '0.8'))


def undersider():
    tjenesteside(
        'ventilasjonsanlegg', 'Levering og montering',
        'Ventilasjonsanlegg i Ørsta og på Sunnmøre | Boska Ventilasjon',
        'Levering og montering av ventilasjonsanlegg til boliger, offentlige bygg, næringsbygg og industri på Sunnmøre. Gratis befaring og tydelig tilbud.',
        'Levering og montering av ventilasjons&shy;anlegg',
        'Jeg leverer og monterer nye ventilasjonsanlegg på hele Sunnmøre. Til private boliger, offentlige bygg, næringsbygg og industri.',
        'prosjekt-08',
        [punkter('Dette får du', 'Tett oppfølging fra første befaring til ferdig anlegg.', [
            'Gratis befaring før jeg gir pris',
            'Et tydelig tilbud uten overraskelser',
            'Montering av aggregat og kanaler',
            'Innregulering av luftmengdene og test av anlegget',
            'Ryddig dokumentasjon når jobben er ferdig',
            'Tett, personlig oppfølging hele veien']),
         tekstdel('Hvorfor et godt ventilasjonsanlegg?', [
            'Et godt ventilasjonsanlegg gir bedre inneklima, lavere energibruk og mer komfort i hverdagen.',
            'Et balansert anlegg trekker brukt luft ut og tilfører frisk luft inn. Hvilket anlegg som passer, kommer an på bygget og hvordan det brukes. Det finner jeg ut sammen med deg på befaringen.'], flate=True),
         befaring_del('prosjekt-10')],
        [('Hva koster et nytt ventilasjonsanlegg?', 'Det kommer an på bygget og hva du trenger. Derfor gir jeg pris etter en gratis og uforpliktende befaring. Du får et tydelig tilbud uten overraskelser.'),
         ('Monterer du i næringsbygg og industri?', 'Ja. Jeg leverer til private boliger, offentlige bygg, næringsbygg og industri.'),
         ('Hvor på Sunnmøre leverer du?', 'Jeg holder til i Ørsta og leverer på hele Sunnmøre.')],
        'Levering og montering av ventilasjonsanlegg')

    tjenesteside(
        'oppgradering', 'Oppgradering og utskifting',
        'Oppgradering og utskifting av ventilasjonsanlegg | Boska Ventilasjon',
        'Har du et eldre ventilasjonsanlegg som ikke gjør jobben? Boska Ventilasjon oppgraderer eller bytter det ut, i Ørsta og på hele Sunnmøre.',
        'Oppgradering og utskifting av ventilasjons&shy;anlegg',
        'Har du et eldre anlegg som ikke gjør jobben lenger? Jeg oppgraderer det eller bytter det ut.',
        'prosjekt-05',
        [punkter('Tegn på at anlegget bør ses på', 'Ser du noe av dette, er det lurt å få anlegget sjekket.', [
            'Luften føles tung eller innestengt',
            'Det blir dugg på vinduene',
            'Anlegget bråker mer enn før',
            'Det lukter i rommene',
            'Du vet ikke når anlegget sist ble sjekket']),
         tekstdel('Oppgradere eller bytte ut?', [
            'Noen ganger holder det å oppgradere anlegget du har. Andre ganger er det bedre å bytte det ut.',
            'Det finner jeg ut på befaringen. Jeg sier fra om hva du trenger, og hva du ikke trenger. Så får du et tydelig tilbud uten overraskelser.'], flate=True),
         befaring_del('prosjekt-03')],
        [('Hva koster det å oppgradere eller bytte anlegget?', 'Det kommer an på anlegget og bygget. Jeg gir pris etter en gratis og uforpliktende befaring.'),
         ('Kan du ta service i stedet?', 'Ja. Er anlegget i grei stand, kan service, vedlikehold og feilsøking være nok. Det får du et ærlig svar på.')],
        'Oppgradering og utskifting av ventilasjonsanlegg')

    tjenesteside(
        'service', 'Service og feilsøking',
        'Service på ventilasjonsanlegg i Ørsta og på Sunnmøre | Boska Ventilasjon',
        'Service, vedlikehold og feilsøking på ventilasjonsanlegg, filterbytte og filteravtale. Boska Ventilasjon i Ørsta, hele Sunnmøre.',
        'Service, vedlikehold og feilsøking',
        'Jeg holder ventilasjonsanlegget i god stand, og finner feilen når noe ikke virker som det skal.',
        'prosjekt-01',
        [punkter('Dette gjør jeg', '', [
            'Service og vedlikehold av ventilasjonsanlegg',
            'Feilsøking når noe ikke virker som det skal',
            'Filterbytte',
            'Kontroll av aggregatet',
            'Måling og dokumentasjon']),
         prisliste([('Filteravtale', 'Jeg minner deg på når det er tid for filterbytte, bytter filteret og gjør en enkel funksjonskontroll av aggregatet. Du trenger bare å åpne døra.', '990 kr', 'filter i tillegg')],
                   'Filteravtale', 'Med en fast filteravtale slipper du å tenke på filterbyttet.'),
         befaring_del('prosjekt-07')],
        [('Hva koster service?', 'Det står ingen fast pris på vanlig service ennå. Ring, så gir jeg pris på telefon eller etter en befaring.'),
         ('Hva er en filteravtale?', 'Jeg minner deg på når det er tid for filterbytte, bytter filteret og gjør en enkel funksjonskontroll av aggregatet. Avtalen koster 990 kr inkl. mva. Filteret kommer i tillegg.'),
         ('Anlegget har stoppet. Hva gjør jeg?', f'Ring meg på <a href="{TEL}">{TLF}</a>, mandag til fredag 07.00 til 16.00.')],
        'Service, vedlikehold og feilsøking av ventilasjonsanlegg')

    tjenesteside(
        'kanalrens', 'Kanalrens',
        'Kanalrens i Ørsta og på Sunnmøre, 3 990 kr | Boska Ventilasjon',
        'Kanalrens med innregulering: rens av kanaler og ventiler, kontroll av aggregat, før- og etterbilder og rapport. 3 990 kr per bolig. Ørsta og hele Sunnmøre.',
        'Kanalrens med innregulering',
        'Jeg renser kanaler og ventiler, kontrollerer aggregatet og regulerer inn luftmengdene. Du får før- og etterbilder og en rapport.',
        'for-etter',
        [punkter('Dette er med', 'Alt dette er med i prisen.', [
            'Rengjøring av avtrekkskanaler',
            'Rengjøring av ventiler',
            'Rengjøring og kontroll av ventilasjonsaggregat',
            'Kontroll og innregulering av luftmengder',
            'Før- og etterbilder av kanalrensen',
            'Rapport']),
         prisliste([('Kanalrens med innregulering', 'Per bolig', '3 990 kr', 'per bolig'),
                    ('Borettslag og sameier', 'Samme kanalrens når flere bestiller sammen. Styret eller flere naboer kan ta kontakt, så får dere et samlet tilbud.', '3 490 kr', 'per bolig')],
                   'Pris', 'Kanalrens har fast pris.'),
         befaring_del('prosjekt-04')],
        [('Hva koster kanalrens?', 'Kanalrens med innregulering koster 3 990 kr per bolig inkl. mva. I borettslag og sameier er prisen 3 490 kr per bolig når flere bestiller sammen.'),
         ('Hva får jeg etterpå?', 'Du får før- og etterbilder av kanalrensen og en rapport.'),
         ('Er filterbytte med?', 'Filterbytte står ikke i listen over det som er med. Spør meg når du bestiller, så finner vi ut av det.'),
         ('Kommer det tillegg?', 'Ved ferje eller reisevei over 30 minutter kommer 490 kr i tillegg.')],
        'Kanalrens med innregulering')

    tjenesteside(
        'befaring', 'Gratis befaring',
        'Gratis befaring av ventilasjon i Ørsta og på Sunnmøre | Boska Ventilasjon',
        'Bestill gratis og uforpliktende befaring. Jeg ser på bygget og anlegget og gir deg et tydelig tilbud uten overraskelser. Hele Sunnmøre.',
        'Gratis og uforpliktende befaring',
        'Jeg kommer ut og ser på jobben. Du får en ærlig vurdering og et tydelig tilbud uten overraskelser. Det koster ingenting.',
        'prosjekt-02',
        [punkter('Slik foregår det', '', [
            'Du tar kontakt på telefon, e-post eller skjemaet',
            'Jeg finner en tid som passer deg',
            'Jeg ser på bygget og anlegget, og hører hva du trenger',
            'Du får et tydelig tilbud uten skjulte kostnader',
            'Sier du ja, er det jeg som gjør jobben, fra start til ferdig arbeid']),
         tekstdel('Hvorfor befaring først?', [
            'Ingen bygg er like. Ved å se på jobben først kan jeg gi deg en riktig pris, ikke et anslag.',
            'Jeg sier fra om hva du trenger, og hva du ikke trenger. Du bestemmer selv om du vil gå videre.'], flate=True)],
        [('Koster befaringen noe?', 'Nei. Befaringen er gratis og uforpliktende.'),
         ('Hvor kommer du?', 'Jeg holder til i Ørsta og leverer på hele Sunnmøre.'),
         ('Hvor raskt svarer du?', f'Jeg svarer som regel samme dag. Haster det, ring <a href="{TEL}">{TLF}</a>.')],
        'Gratis befaring av ventilasjon')

    # Prosjekter
    main = '''
  <main id="innhold">
    <section class="side-topp side-topp-enkel">
      <div class="ramme">
        <nav class="sti" aria-label="Brødsmuler"><a href="/">Forside</a><span aria-hidden="true">/</span><span aria-current="page">Prosjekter</span></nav>
        <h1>Prosjekter</h1>
        <p class="ingress">Et utvalg av jobber jeg har gjort. Trykk på et bilde for å se det større.</p>
      </div>
    </section>
    <section class="prosjekter-alle">
      <div class="ramme">
        <div class="galleri">
        <!-- GALLERI:START (lages av verktoy/galleri.py fra mappa prosjekter/, ikke rediger for hånd) -->
        <!-- GALLERI:SLUTT -->
        </div>
      </div>
    </section>''' + kontakt_del() + '\n  </main>\n'
    skriv('prosjekter.html', hode('Prosjekter | Boska Ventilasjon', 'Bilder fra ventilasjonsjobber Boska Ventilasjon har gjort i Ørsta og på Sunnmøre.', '/prosjekter',
                                  ld_side('/prosjekter', 'Prosjekter')) + topp('prosjekter') + main + bunn(lysboks=True))
    SIDER.append(('/prosjekter', '0.7'))

    # Om oss
    main = '\n  <main id="innhold">' + side_topp('Om meg', 'Om Boska Ventilasjon',
        'Boska Ventilasjon holder til i Ørsta og leverer ventilasjon på hele Sunnmøre. Firmaet drives av Tommy Boska.', TOMMY_BILDE) + \
        punkter('Det jeg står for', 'Kvalitet, trygghet og forutsigbarhet.', [
            '<strong>Tydelig tilbud.</strong> Du vet hva jobben koster før jeg starter. Ingen overraskelser.',
            '<strong>God kommunikasjon.</strong> Du vet hele tiden hva som skjer.',
            '<strong>Samme person hele veien.</strong> Du snakker med meg fra første befaring til ferdig arbeid. Du får tilbudet fra meg, og det er jeg som gjør jobben.',
            '<strong>Punktlighet.</strong> Jeg møter opp til avtalt tid. Blir noe forsinket, sier jeg fra i god tid.',
            '<strong>Dokumentert arbeid.</strong> Du får dokumentasjon på utført arbeid.']) + \
        tekstdel('Tommy Boska', [
            'Tommy har lang erfaring fra byggebransjen og flere år innen ventilasjon og tekniske installasjoner. Han er kjent for å være punktlig, nøyaktig og opptatt av kvalitet.',
            'Boska Ventilasjon driver bare med ventilasjon.',
            'Det viktigste for Tommy er at du er fornøyd med både resultatet og opplevelsen.'], flate=True) + \
        anmeldelser() + kontakt_del() + '\n  </main>\n'
    skriv('om-oss.html', hode('Om meg | Boska Ventilasjon i Ørsta', 'Boska Ventilasjon i Ørsta drives av Tommy Boska. Kvalitet, trygghet og forutsigbarhet, med tydelig tilbud og tett oppfølging.', '/om-oss',
                              ld_side('/om-oss', 'Om meg')) + topp('om-oss') + main + bunn())
    SIDER.append(('/om-oss', '0.7'))

    # Kontakt
    faq_k = [FAQ_FORSIDE[0], FAQ_FORSIDE[1], FAQ_FORSIDE[5]]
    main = '''
  <main id="innhold">
    <section class="side-topp side-topp-enkel">
      <div class="ramme">
        <nav class="sti" aria-label="Brødsmuler"><a href="/">Forside</a><span aria-hidden="true">/</span><span aria-current="page">Kontakt</span></nav>
      </div>
    </section>''' + kontakt_del('Kontakt og gratis befaring', 'h1') + sporsmal(faq_k) + '\n  </main>\n'
    skriv('kontakt.html', hode('Kontakt | Boska Ventilasjon i Ørsta', f'Ring {TLF_RA} eller send en henvendelse til Boska Ventilasjon. Gratis og uforpliktende befaring i Ørsta og på hele Sunnmøre.', '/kontakt',
                               ld_side('/kontakt', 'Kontakt', faq=faq_k)) + topp('kontakt') + main + bunn())
    SIDER.append(('/kontakt', '0.7'))



# ---------- Kundegruppene ----------

def kundesider():
    tjenesteside(
        'privat', 'Private boliger',
        'Ventilasjon for private boliger i Ørsta og på Sunnmøre | Boska Ventilasjon',
        'Nytt ventilasjonsanlegg, oppgradering, service, filteravtale og kanalrens for eneboliger og leiligheter på Sunnmøre. Gratis befaring.',
        'Ventilasjon for private boliger',
        'Jeg hjelper deg med ventilasjonen hjemme. Fra nytt anlegg til service, filterbytte og kanalrens. Jeg holder til i Ørsta og leverer på hele Sunnmøre.',
        'prosjekt-07',
        [punkter('Dette kan jeg hjelpe deg med', '', [
            '<a href="/ventilasjonsanlegg" class="tekst-lenke">Nytt ventilasjonsanlegg</a> i boligen',
            '<a href="/oppgradering" class="tekst-lenke">Oppgradering eller utskifting</a> av et eldre anlegg',
            '<a href="/service" class="tekst-lenke">Service, vedlikehold og feilsøking</a>',
            'Filteravtale, så du slipper å huske filterbyttet',
            '<a href="/kanalrens" class="tekst-lenke">Kanalrens med innregulering</a>']),
         prisliste([('Kanalrens med innregulering', 'Rens av kanaler og ventiler, kontroll av aggregat, innregulering, før- og etterbilder og rapport', '3 990 kr', 'per bolig'),
                    ('Filteravtale', 'Påminnelse, filterbytte og enkel funksjonskontroll av aggregatet', '990 kr', 'filter i tillegg'),
                    ('Befaring', 'Jeg ser på jobben og gir deg et tydelig tilbud', 'Gratis', '')],
                   'Priser for boliger', 'Kanalrens og filteravtale har fast pris. Nye anlegg og oppgradering gir jeg pris på etter en gratis befaring.'),
         sitat_del(0)],
        [('Hva koster kanalrens i en bolig?', 'Kanalrens med innregulering koster 3 990 kr per bolig inkl. mva.'),
         ('Kan du montere nytt anlegg i en eldre bolig?', 'Ta kontakt, så ser jeg på boligen på en gratis befaring og gir deg et tydelig tilbud.'),
         ('Hvor på Sunnmøre kommer du?', 'Jeg holder til i Ørsta og leverer på hele Sunnmøre.')],
        'Ventilasjon for private boliger')

    tjenesteside(
        'borettslag', 'Borettslag og sameier',
        'Kanalrens for borettslag og sameier, 3 490 kr per bolig | Boska Ventilasjon',
        'Kanalrens med innregulering for borettslag og sameier på Sunnmøre: 3 490 kr per bolig når flere bestiller sammen. Samlet tilbud til styret.',
        'Kanalrens og ventilasjon for borettslag og sameier',
        'Når flere i samme borettslag eller sameie bestiller kanalrens sammen, koster det 3 490 kr per bolig. Styret eller flere naboer kan ta kontakt, så får dere et samlet tilbud.',
        'prosjekt-09',
        [prisliste([('Kanalrens med innregulering', 'Når flere i samme borettslag eller sameie bestiller sammen', '3 490 kr', 'per bolig'),
                    ('Kanalrens for én bolig', 'Samme jobb, bestilt alene', '3 990 kr', 'per bolig')],
                   'Pris for borettslag og sameier', 'Alle boligene får samme kanalrens med innregulering.'),
         punkter('Dette er med for hver bolig', '', [
            'Rengjøring av avtrekkskanaler',
            'Rengjøring av ventiler',
            'Rengjøring og kontroll av ventilasjonsaggregat',
            'Kontroll og innregulering av luftmengder',
            'Før- og etterbilder av kanalrensen',
            'Rapport']),
         tekstdel('Slik går dere fram', [
            'Styret eller noen av beboerne tar kontakt på telefon, e-post eller skjemaet. Fortell hvor mange boliger det gjelder og hvor dere holder til.',
            'Så får dere et samlet tilbud fra meg, og vi avtaler tider som passer. Hver bolig får før- og etterbilder og en rapport.'], flate=True)],
        [('Hvor mange må bestille for å få 3 490 kr?', 'Prisen gjelder når flere i samme borettslag eller sameie bestiller sammen. Ta kontakt, så får dere et samlet tilbud.'),
         ('Hva får hver beboer etterpå?', 'Før- og etterbilder av kanalrensen og en rapport.'),
         ('Gjør du mer enn kanalrens?', 'Ja. Jeg tar også service, vedlikehold og feilsøking, og jeg oppgraderer og bytter ut ventilasjonsanlegg.')],
        'Kanalrens for borettslag og sameier')

    tjenesteside(
        'naering', 'Næring, offentlig og industri',
        'Ventilasjon for næringsbygg, offentlige bygg og industri | Boska Ventilasjon',
        'Levering, montering, oppgradering og service av ventilasjonsanlegg i næringsbygg, offentlige bygg og industri på Sunnmøre. Gratis befaring.',
        'Ventilasjon for næringsbygg, offentlige bygg og industri',
        'Jeg leverer og monterer ventilasjonsanlegg, oppgraderer gamle anlegg og tar service og feilsøking i næringsbygg, offentlige bygg og industri på hele Sunnmøre.',
        'prosjekt-04',
        [punkter('Dette gjør jeg', 'Pris gir jeg etter en gratis og uforpliktende befaring.', [
            '<a href="/ventilasjonsanlegg" class="tekst-lenke">Levering og montering</a> av ventilasjonsanlegg',
            '<a href="/oppgradering" class="tekst-lenke">Oppgradering og utskifting</a> av eksisterende anlegg',
            '<a href="/service" class="tekst-lenke">Service, vedlikehold og feilsøking</a>',
            '<a href="/kanalrens" class="tekst-lenke">Kanalrens med innregulering</a>',
            'Måling og dokumentasjon']),
         tekstdel('Tydelig tilbud og tett oppfølging', [
            'Du får et tydelig tilbud uten overraskelser, god kommunikasjon og tett, personlig oppfølging fra første befaring til ferdig arbeid.',
            'Når jobben er ferdig, får du ryddig dokumentasjon på arbeidet.'], flate=True),
         befaring_del('prosjekt-02')],
        [('Hva koster ventilasjon i et næringsbygg?', 'Det kommer an på bygget og hva dere trenger. Jeg gir pris etter en gratis og uforpliktende befaring.'),
         ('Tar du oppdrag i offentlige bygg?', 'Ja. Jeg leverer til private boliger, offentlige bygg, næringsbygg og industri.'),
         ('Hvor raskt svarer du?', f'Jeg svarer som regel samme dag. Haster det, ring <a href="{TEL}">{TLF}</a>.')],
        'Ventilasjon for næringsbygg, offentlige bygg og industri')


def sitat_del(i):
    t, n = ANMELDELSER[i]
    return f"""
    <section class="sitat-del" aria-label="Kundeanmeldelse">
      <div class="ramme ramme-smal">
        <figure><blockquote>«{t}»</blockquote><figcaption>{n}<span>Google-anmeldelse</span></figcaption></figure>
      </div>
    </section>"""


# ---------- Artiklene ----------

ARTIKKELTEKST = {
    'hva-bor-et-tilbud-pa-ventilasjon-inneholde': ('Et godt tilbud skal ikke gi deg overraskelser når regningen kommer. Her er det du bør se etter før du sier ja til en ventilasjonsjobb.', [
        ('Hva jobben omfatter', '<p>Tilbudet bør si tydelig hva som skal gjøres. Gjelder det et nytt anlegg, en oppgradering, service eller kanalrens? Står det hva som er med, er det lettere å sammenligne, og lettere å se hva som ikke er med.</p>'),
        ('Prisen, og hva som er med i den', '<p>Se etter én pris for jobben, og en liste over hva den dekker. Hos meg har kanalrens med innregulering fast pris, 3 990 kr per bolig inkl. mva., og listen over hva som er med står på <a href="/kanalrens">siden om kanalrens</a>. Andre jobber gir jeg pris på etter en gratis befaring.</p>'),
        ('Tillegg som kan komme', '<p>Spør om noe kan komme i tillegg. Hos meg er det bare reisen: ved ferje eller reisevei over 30 minutter kommer 490 kr i tillegg. Det står i tilbudet før du sier ja.</p>'),
        ('Dokumentasjon når jobben er ferdig', '<p>Du bør få dokumentasjon på det som er gjort. Etter kanalrens får du før- og etterbilder og en rapport. Etter andre jobber får du ryddig dokumentasjon på arbeidet.</p>'),
        ('Hvem du har kontakt med', '<p>Et tilbud er også en avtale med folk. Spør hvem du kan ringe underveis. Hos meg snakker du med samme person fra første befaring til ferdig arbeid.</p>'),
        ('Slik gjør jeg det', '<p>Jeg kommer på en gratis og uforpliktende befaring, ser på bygget og anlegget, og sier fra om hva du trenger, og hva du ikke trenger. Så får du et tydelig tilbud uten overraskelser, og du bestemmer selv. <a href="/artikler/slik-foregar-en-befaring">Les hvordan befaringen foregår</a>.</p>'),
    ]),
    'trenger-jeg-a-bytte-ventilasjonsanlegget': ('Kort svar: ikke alltid. Mange anlegg blir gode igjen med service eller en oppgradering. Andre ganger er det bedre å bytte. Slik finner du ut hva som gjelder for deg.', [
        ('Tegn på at anlegget ikke gjør jobben', '<p>Tung eller innestengt luft, dugg på vinduene, lukt som blir hengende igjen og et anlegg som bråker mer enn før, er alle tegn på at noe bør ses på. <a href="/artikler/tegn-pa-at-ventilasjonen-trenger-service">Les mer om tegnene</a>.</p>'),
        ('Når service kan være nok', '<p>Er anlegget i grei stand, kan det holde med service, filterbytte og kanalrens med innregulering. Da får anlegget riktige luftmengder igjen, og du får dokumentasjon på hva som er gjort.</p>'),
        ('Når en oppgradering kan være riktig', '<p>Noen ganger er det enkelte deler som ikke lenger gjør jobben. Da kan det være nok å oppgradere anlegget i stedet for å bytte alt.</p>'),
        ('Når det kan lønne seg å bytte', '<p>Har du bygget om, tatt i bruk flere rom eller endret hvordan bygget brukes, er det ikke sikkert anlegget klarer behovet lenger. Er anlegget gammelt og slitt, kan det også være bedre å bytte det ut enn å fortsette å reparere.</p>'),
        ('Slik finner du ut', '<p>Det enkleste er å få noen til å se på det. På en gratis befaring ser jeg på bygget og anlegget, og sier fra om hva du trenger, og hva du ikke trenger. Så får du et tydelig tilbud, og du bestemmer selv. <a href="/oppgradering">Les mer om oppgradering og utskifting</a>.</p>'),
    ]),
    'hvordan-finner-jeg-ut-om-ventilasjonen-fungerer': ('Mye kan du merke selv, uten å åpne noe. Men for å vite om anlegget gir riktige luftmengder, må det måles.', [
        ('Det du kan merke selv', '<ul><li>Føles luften frisk, eller tung og innestengt?</li><li>Blir det dugg på innsiden av vinduene?</li><li>Blir lukt hengende igjen etter matlaging eller dusjing?</li><li>Bråker anlegget mer enn før?</li><li>Vet du når filteret sist ble byttet?</li></ul>'),
        ('Det du ikke ser', '<p>Om anlegget trekker riktig mengde luft inn og ut i hvert rom, kan du ikke se. Over tid samler støv og smuss seg i kanalene, og filtrene tettes. Det skjer gradvis, og derfor merker mange det ikke før det har gått en stund.</p>'),
        ('Få det målt', '<p>Når jeg tar kanalrens med innregulering, kontrollerer jeg aggregatet og måler og regulerer inn luftmengdene. Du får før- og etterbilder og en rapport, så du vet hvordan anlegget står til. <a href="/kanalrens">Les mer om kanalrens</a>.</p>'),
        ('Åpne aggregatet selv?', '<p>Jeg anbefaler ikke å åpne aggregatet eller gjøre tekniske endringer selv. Ring meg heller, så ser jeg på det.</p>'),
    ]),
    'hvorfor-rense-ventilasjonskanalene': ('Et ventilasjonsanlegg flytter mye luft. Over tid følger støv og smuss med, og noe av det blir liggende i kanalene.', [
        ('Det som skjer i kanalene', '<p>Støv og smuss samler seg gradvis på innsiden av kanalene og i ventilene. Bildet over er fra et kjøkkenavtrekk før rens. Da må anlegget jobbe hardere for å få luften gjennom, og luften du puster inn blir dårligere.</p>'),
        ('Hva en kanalrens gjør', '<ul><li>Rengjøring av avtrekkskanaler</li><li>Rengjøring av ventiler</li><li>Rengjøring og kontroll av ventilasjonsaggregat</li><li>Kontroll og innregulering av luftmengder</li><li>Før- og etterbilder av kanalrensen</li><li>Rapport</li></ul>'),
        ('Hvorfor innregulering', '<p>Etter rensen regulerer jeg inn luftmengdene, så anlegget gir riktig mengde luft i rommene. Et anlegg som er riktig regulert, gir bedre inneklima og trenger ikke jobbe hardere enn det må.</p>'),
        ('Hva det koster', '<p>Kanalrens med innregulering koster 3 990 kr per bolig inkl. mva. I borettslag og sameier er prisen 3 490 kr per bolig når flere bestiller sammen. <a href="/artikler/hva-koster-kanalrens">Les mer om prisen</a>.</p>'),
    ]),
    'hva-er-balansert-ventilasjon': ('Et balansert ventilasjonsanlegg tar brukt luft ut av boligen og tilfører frisk luft inn, i like store mengder.', [
        ('Slik virker det', '<p>Anlegget har ett kanalnett som trekker luft ut fra rom som bad, vaskerom og kjøkken, og ett som blåser frisk luft inn i rom som stue og soverom. Et aggregat styrer luften.</p>'),
        ('Varmen tas vare på', '<p>De fleste balanserte anlegg har en varmegjenvinner. Den bruker varmen fra luften som går ut til å varme opp den friske luften som kommer inn. Derfor kan et godt anlegg gi bedre inneklima og lavere energibruk samtidig.</p>'),
        ('Filtrene', '<p>Lufta som kommer inn går gjennom et filter. Filteret må byttes jevnlig for at anlegget skal fungere som det skal. Med en <a href="/artikler/hva-er-en-filteravtale">filteravtale</a> minner jeg deg på det og bytter filteret for deg.</p>'),
        ('Vurderer du balansert ventilasjon?', '<p>Jeg leverer og monterer ventilasjonsanlegg på hele Sunnmøre. Hvilket anlegg som passer, kommer an på bygget og hvordan det brukes. Det finner jeg ut sammen med deg på en gratis befaring. <a href="/ventilasjonsanlegg">Les mer om levering og montering</a>.</p>'),
    ]),
    'hva-er-en-filteravtale': ('Filteret i ventilasjonsanlegget må byttes jevnlig. Med en filteravtale slipper du å huske det.', [
        ('Dette er med', '<ul><li>Påminnelse når det er tid for filterbytte</li><li>Filterbytte</li><li>Enkel funksjonskontroll av aggregatet</li></ul><p>Du trenger bare å åpne døra.</p>'),
        ('Hva det koster', '<p>Filteravtalen koster 990 kr inkl. mva. Pris på filter kommer i tillegg.</p>'),
        ('Hvorfor filteret er viktig', '<p>Filteret tar støv ut av lufta som kommer inn. Et tett filter gjør at anlegget må jobbe hardere og gir dårligere luft.</p>'),
        ('Slik får du en filteravtale', '<p>Ring, send e-post eller bruk skjemaet, og si at du vil ha filteravtale. <a href="/service">Les mer om service og vedlikehold</a>.</p>'),
    ]),
    'hva-koster-kanalrens': ('Kanalrens med innregulering koster 3 990 kr per bolig hos Boska Ventilasjon. I borettslag og sameier er prisen 3 490 kr per bolig når flere bestiller sammen.', [
        ('Dette er med i prisen', '<p>Prisen er fast, og dette er med:</p><ul><li>Rengjøring av avtrekkskanaler</li><li>Rengjøring av ventiler</li><li>Rengjøring og kontroll av ventilasjonsaggregat</li><li>Kontroll og innregulering av luftmengder</li><li>Før- og etterbilder av kanalrensen</li><li>Rapport</li></ul>'),
        ('Borettslag og sameier', '<p>Når flere i samme borettslag eller sameie bestiller sammen, koster kanalrensen 3 490 kr per bolig. Styret eller flere naboer kan ta kontakt, så får dere et samlet tilbud. <a href="/borettslag">Les mer om kanalrens for borettslag og sameier</a>.</p>'),
        ('Kommer det tillegg?', '<p>Alle priser er inkl. mva. Ved ferje eller reisevei over 30 minutter kommer 490 kr i tillegg.</p>'),
        ('Hvorfor fast pris?', '<p>Du skal vite hva jobben koster før jeg starter. Det er en del av det Boska Ventilasjon står for: et tydelig tilbud uten overraskelser.</p>'),
    ]),
    'tegn-pa-at-ventilasjonen-trenger-service': ('Et ventilasjonsanlegg sier sjelden ifra med en gang. Her er fem tegn det er lurt å se etter, og hva du kan gjøre.', [
        ('1. Luften føles tung eller innestengt', '<p>Får du ikke nok frisk luft inn, merker du det ofte først som tung luft, særlig om morgenen eller når det er mange i rommet.</p>'),
        ('2. Det blir dugg på vinduene', '<p>Dugg på innsiden av vinduene kan bety at fuktig luft ikke kommer seg ut slik den skal.</p>'),
        ('3. Anlegget bråker mer enn før', '<p>Nye lyder eller mer støy enn vanlig er et tegn på at noe bør ses på.</p>'),
        ('4. Det lukter i rommene', '<p>Lukt som blir hengende igjen, kan bety at avtrekket ikke gjør jobben.</p>'),
        ('5. Du vet ikke når anlegget sist ble sjekket', '<p>Over tid samler støv og smuss seg i kanalene, og filtrene tettes. Da må anlegget jobbe hardere. Vet du ikke når det sist ble gjort noe, er det lurt å få det sjekket.</p>'),
        ('Hva kan du gjøre?', '<p>Jeg tar <a href="/service">service, vedlikehold og feilsøking</a>, og <a href="/kanalrens">kanalrens med innregulering</a>. Med en filteravtale minner jeg deg på når det er tid for filterbytte. Er anlegget gammelt, ser jeg på om det bør <a href="/oppgradering">oppgraderes eller byttes ut</a>.</p>'),
    ]),
    'slik-foregar-en-befaring': ('Før jeg gir pris på et nytt anlegg, en oppgradering eller en større jobb, kommer jeg på befaring. Den er gratis og uforpliktende.', [
        ('Du tar kontakt', '<p>Ring, send e-post eller bruk skjemaet. Fortell kort hva det gjelder og hvor jobben er. Jeg finner en tid som passer deg.</p>'),
        ('Jeg ser på bygget og anlegget', '<p>På befaringen ser jeg på bygget og anlegget, og hører hva du trenger. Jeg sier fra om hva du trenger, og hva du ikke trenger.</p>'),
        ('Du får et tydelig tilbud', '<p>Etterpå får du et tydelig tilbud uten skjulte kostnader. Så bestemmer du selv om du vil gå videre.</p>'),
        ('Sier du ja', '<p>Da er det jeg som gjør jobben, fra start til ferdig arbeid. Du snakker med meg hele veien, og får ryddig dokumentasjon når jobben er ferdig.</p>'),
    ]),
}


def artikler_sider():
    for slug, tittel, utdrag, bildenavn in ARTIKLER:
        ingress, deler = ARTIKKELTEKST[slug]
        if bildenavn.startswith('prosjekt-'):
            bh = bilde(bildenavn, '', '(max-width: 860px) 92vw, 820px', straks=True, fokus=FOKUS.get(bildenavn))
        else:
            bh = f'<img src="/bilder/{bildenavn}.webp" width="680" height="510" alt="" fetchpriority="high" decoding="async" style="object-position:{FOKUS.get(bildenavn, "50% 50%")}">'
        tekst = ''.join(f'<h2>{h}</h2>{fast(t)}' for h, t in deler)
        sti = f'/artikler/{slug}'
        main = f"""
  <main id="innhold">
    <article class="artikkel">
      <div class="ramme ramme-smal">
        <nav class="sti" aria-label="Brødsmuler"><a href="/">Forside</a><span aria-hidden="true">/</span><a href="/artikler">Artikler</a><span aria-hidden="true">/</span><span aria-current="page">{tittel}</span></nav>
        <h1>{del_ord(tittel)}</h1>
        <p class="ingress">{fast(ingress)}</p>
        <div class="artikkel-bilde">{bh}<span class="bilde-merke"><img src="/bilder/logo-topp.webp" alt="" width="304" height="108" decoding="async"></span></div>
        {tekst}
        <div class="artikkel-kort"><p><strong>Vil du ha hjelp?</strong> Ring <a href="{TEL}">{TLF}</a> eller <a href="/kontakt">bestill en gratis befaring</a>. Jeg holder til i Ørsta og leverer på hele Sunnmøre.</p></div>
      </div>
    </article>
{andre_artikler(slug)}
  </main>
"""
        ld = {'@context': 'https://schema.org', '@graph': [
            {'@type': 'Article', 'headline': tittel, 'description': utdrag, 'inLanguage': 'nb-NO', 'datePublished': DATO, 'dateModified': DATO,
             'author': {'@id': DOMENE + '/#bedrift'}, 'publisher': {'@id': DOMENE + '/#bedrift'}, 'mainEntityOfPage': DOMENE + sti,
             'image': DOMENE + (f'/bilder/galleri/{bildenavn}-stor.webp' if bildenavn.startswith('prosjekt-') else f'/bilder/{bildenavn}.webp')},
            {'@type': 'BreadcrumbList', 'itemListElement': [
                {'@type': 'ListItem', 'position': 1, 'name': 'Forside', 'item': DOMENE + '/'},
                {'@type': 'ListItem', 'position': 2, 'name': 'Artikler', 'item': DOMENE + '/artikler'},
                {'@type': 'ListItem', 'position': 3, 'name': tittel, 'item': DOMENE + sti}]},
            ORG]}
        os.makedirs(os.path.join(ROT, 'artikler'), exist_ok=True)
        forlast = ''
        if bildenavn.startswith('prosjekt-'):
            from PIL import Image
            b1 = Image.open(os.path.join(ROT, 'bilder', 'galleri', f'{bildenavn}-liten.webp')).size[0]
            b2 = Image.open(os.path.join(ROT, 'bilder', 'galleri', f'{bildenavn}-stor.webp')).size[0]
            forlast = (f'  <link rel="preload" as="image" type="image/webp" imagesrcset="/bilder/galleri/{bildenavn}-liten.webp {b1}w, '
                       f'/bilder/galleri/{bildenavn}-stor.webp {b2}w" imagesizes="(max-width: 860px) 92vw, 820px" fetchpriority="high">\n')
        else:
            forlast = f'  <link rel="preload" as="image" type="image/webp" href="/bilder/{bildenavn}.webp" fetchpriority="high">\n'
        skriv(f'artikler/{slug}.html', hode(f'{tittel} | Boska Ventilasjon', utdrag, sti, ld, forlast) + topp('artikler/' + slug) + main + bunn())
        SIDER.append((sti, '0.6'))

    kort = ''.join(artikkelkort(*x) for x in ARTIKLER)
    main = f"""
  <main id="innhold">
    <section class="side-topp side-topp-enkel">
      <div class="ramme">
        <nav class="sti" aria-label="Brødsmuler"><a href="/">Forside</a><span aria-hidden="true">/</span><span aria-current="page">Artikler</span></nav>
        <h1>Artikler og råd om ventilasjon</h1>
        <p class="ingress">Korte svar på det folk spør meg om. Finner du ikke svaret, ring <a href="{TEL}">{TLF}</a>.</p>
      </div>
    </section>
    <section class="artikler" style="background:#fff;padding-top:48px">
      <div class="ramme"><div class="art-rad">{kort}</div></div>
    </section>
{kontakt_del()}
  </main>
"""
    skriv('artikler.html', hode('Artikler og råd om ventilasjon | Boska Ventilasjon', 'Artikler om kanalrens, service og befaring fra Boska Ventilasjon i Ørsta.', '/artikler',
                                ld_side('/artikler', 'Artikler')) + topp('artikler') + main + bunn())
    SIDER.append(('/artikler', '0.6'))


def andre_artikler(unntatt):
    kort = ''.join(artikkelkort(*x) for x in [y for y in ARTIKLER if y[0] != unntatt][:3])
    return f"""
    <section class="artikler" aria-labelledby="flere-tittel">
      <div class="ramme">
        <h2 id="flere-tittel" style="margin-bottom:2.5rem">Flere artikler</h2>
        <div class="art-rad">{kort}</div>
      </div>
    </section>"""

PERSONVERN_JEG = [
    ('Opplysningene sendes som e-post til Tommy via tjenesten Web3Forms. Vi bruker dem bare', 'Opplysningene sendes som e-post til meg via tjenesten Web3Forms. Jeg bruker dem bare'),
    ('sendes via vår server hos Cloudflare', 'sendes via serveren til nettsiden hos Cloudflare'),
    ('Vi lagrer ikke samtalene selv.', 'Jeg lagrer ikke samtalene selv.'),
    ('sender chatboten dette som e-post til Tommy via Web3Forms', 'sender chatboten dette som e-post til meg via Web3Forms'),
    ('Trenger du hjelp med noe slikt, ring oss heller.', 'Trenger du hjelp med noe slikt, ring meg heller.'),
    ('Vi bruker sessionStorage i nettleseren din til to ting', 'Jeg bruker sessionStorage i nettleseren din til to ting'),
    ('Skrifttypene ligger på vår egen server', 'Skrifttypene ligger på nettsidens egen server'),
    ('Hvor lenge vi tar vare på opplysningene', 'Hvor lenge jeg tar vare på opplysningene'),
    ('chatboten tar vi vare på så lenge', 'chatboten tar jeg vare på så lenge'),
    ('som vi er pålagt å ta vare på', 'som jeg er pålagt å ta vare på'),
    ('innsyn i hva vi har lagret om deg', 'innsyn i hva jeg har lagret om deg'),
    ('når vi ikke lenger trenger dem', 'når jeg ikke lenger trenger dem'),
    ('så ordner vi det. Mener du at vi behandler', 'så ordner jeg det. Mener du at jeg behandler'),
    ('Endrer vi måten vi behandler personopplysninger på, oppdaterer vi denne siden.', 'Endrer jeg måten jeg behandler personopplysninger på, oppdaterer jeg denne siden.'),
]


def personvern_og_404():
    pv = open(os.path.join(ROT, 'personvern.html'), encoding='utf-8').read()
    m = re.search(r'<div class="juridisk">(.*?)<p style="margin-top:2.5rem">', pv, re.S)
    innhold = m.group(1) if m else ''
    innhold = innhold.replace(' Kartet på kontaktsiden hentes fra Google bare når du trykker «Vis kart». Da kan Google lagre informasjonskapsler og få IP-adressen din.', '')
    innhold = innhold.replace('Jeg bruker sessionStorage i nettleseren din til én ting: å ta vare på chatsamtalen til du lukker fanen.', 'Jeg bruker sessionStorage i nettleseren din til to ting: å huske at du har sett introen på forsiden, så den ikke vises igjen, og å ta vare på chatsamtalen. Begge deler slettes når du lukker fanen.')
    for a, b in PERSONVERN_JEG:
        innhold = innhold.replace(a, b)
    if 'Google Maps' not in innhold:
        innhold = innhold.replace('Nettsiden bruker ingen informasjonskapsler (cookies) og ingen sporingsverktøy for annonser eller analyse.',
                              'Nettsiden bruker ingen informasjonskapsler (cookies) og ingen sporingsverktøy for annonser eller analyse. Kartet over Ørsta på nettsiden hentes fra Google Maps. Når kartet vises, kan Google lagre informasjonskapsler og få IP-adressen din.')
    main = f'''
  <main id="innhold">
    <section class="side-topp side-topp-enkel">
      <div class="ramme">
        <nav class="sti" aria-label="Brødsmuler"><a href="/">Forside</a><span aria-hidden="true">/</span><span aria-current="page">Personvern</span></nav>
        <h1>Slik tar jeg vare på opplysningene dine</h1>
        <p class="ingress">Kort og ærlig om hva jeg samler inn på nettsiden, hvorfor, og hvilke rettigheter du har. Sist oppdatert 28. november 2026.</p>
        <div class="juridisk">{innhold}<p style="margin-top:2.5rem"><a href="/kontakt" class="knapp knapp-mork">Ta kontakt</a></p>
        </div>
      </div>
    </section>
  </main>
'''
    skriv('personvern.html', hode('Personvern | Boska Ventilasjon', 'Slik behandler Boska Ventilasjon personopplysninger fra kontaktskjemaet, chatboten og nettsiden.', '/personvern',
                                  ld_side('/personvern', 'Personvern')) + topp() + main + bunn())
    SIDER.append(('/personvern', '0.3'))
    main = f'''
  <main id="innhold">
    <section class="side-topp side-topp-enkel">
      <div class="ramme">
        <h1>Denne siden finnes ikke</h1>
        <p class="ingress">Lenken kan være gammel eller skrevet feil. Gå til <a href="/">forsiden</a>, eller ring meg på <a href="{TEL}">{TLF}</a>.</p>
        <p style="margin-top:2rem"><a href="/" class="knapp knapp-mork">Til forsiden</a></p>
      </div>
    </section>
  </main>
'''
    skriv('404.html', hode('Siden finnes ikke | Boska Ventilasjon', 'Siden finnes ikke.', '/404', {'@context': 'https://schema.org', '@graph': [ORG]}, robots='noindex') + topp() + main + bunn())


def sitemap_og_llms():
    rader = '\n'.join(f'  <url><loc>{DOMENE}{s}</loc><lastmod>{DATO}</lastmod><priority>{p}</priority></url>' for s, p in SIDER)
    open(os.path.join(ROT, 'sitemap.xml'), 'w', encoding='utf-8').write(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{rader}\n</urlset>\n')
    tj = '\n'.join(f'- [{ln}]({DOMENE}/{s}): {t}' for s, kn, ln, b, t in TJENESTER)
    open(os.path.join(ROT, 'llms.txt'), 'w', encoding='utf-8').write(f'''# Boska Ventilasjon

> Din lokale ventilasjonspartner på Sunnmøre. Boska Ventilasjon holder til i Ørsta i Møre og Romsdal og leverer på hele Sunnmøre. Firmaet drives av Tommy Boska. Kunder er private boliger, offentlige bygg, næringsbygg og industri. Befaringen er gratis og uforpliktende.

## Tjenester

{tj}
- [Gratis befaring]({DOMENE}/befaring): Tommy ser på jobben og gir et tydelig tilbud uten overraskelser

## Priser (inkl. mva.)

- Kanalrens med innregulering: 3 990 kr per bolig
- Borettslag og sameier: 3 490 kr per bolig når flere bestiller sammen
- Filteravtale: 990 kr, pris på filter kommer i tillegg
- Ferje og reisevei over 30 minutter: 490 kr i tillegg
- Andre jobber: pris etter gratis befaring

## Sider

- [Prosjekter]({DOMENE}/prosjekter)
- [Om meg]({DOMENE}/om-oss)
- [Kontakt]({DOMENE}/kontakt)
- [Personvern]({DOMENE}/personvern)

## Kontakt

- Telefon: +47 941 68 653 (mandag til fredag 07.00 til 16.00)
- E-post: {EPOST}
- Sted: Ørsta, Møre og Romsdal. Leverer på hele Sunnmøre.
- Org.nr.: 934 122 615
- [Bestill befaring (agent-skill)]({DOMENE}/.well-known/agent-skills/bestill-befaring/SKILL.md)
''')
    print('skrev sitemap.xml og llms.txt')


if __name__ == '__main__':
    forside()
    undersider()
    kundesider()
    artikler_sider()
    personvern_og_404()
    sitemap_og_llms()
