/* Boska Ventilasjon */
(() => {
  'use strict';
  document.documentElement.classList.add('js');

  /* Introen: trykk eller tast for å hoppe over, og fjern den helt når den er ferdig */
  const intro = document.querySelector('.intro');
  if (intro) {
    const ferdig = () => intro.remove();
    intro.addEventListener('animationend', (e) => { if (e.animationName === 'introUt') ferdig(); });
    const hopp = () => { intro.classList.add('ferdig'); document.querySelectorAll('.helt-tekst > *').forEach((el) => { el.style.animationDelay = '0s'; }); };
    intro.addEventListener('click', hopp);
    window.addEventListener('keydown', hopp, { once: true });
  }

  /* Meny på mobil */
  const knapp = document.querySelector('.meny-knapp');
  const meny = document.getElementById('mobilmeny');
  if (knapp && meny) {
    const topp = document.querySelector('.topp');
    const sett = (apen) => {
      if (apen && topp) meny.style.setProperty('--mm-topp', Math.max(0, Math.round(topp.getBoundingClientRect().bottom)) + 'px');
      knapp.setAttribute('aria-expanded', String(apen));
      knapp.setAttribute('aria-label', apen ? 'Lukk meny' : 'Åpne meny');
      meny.classList.toggle('apen', apen);
      document.documentElement.classList.toggle('meny-apen', apen);
    };
    knapp.addEventListener('click', () => sett(knapp.getAttribute('aria-expanded') !== 'true'));
    meny.addEventListener('click', (e) => { if (e.target.closest('a')) sett(false); });
    document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && meny.classList.contains('apen')) { sett(false); knapp.focus(); } });
    matchMedia('(min-width: 1121px)').addEventListener('change', (e) => { if (e.matches) sett(false); });
    /* Bare én gruppe åpen om gangen */
    const grupper = [...meny.querySelectorAll('.mm-gruppe')];
    grupper.forEach((g) => g.addEventListener('toggle', () => { if (g.open) grupper.forEach((x) => { if (x !== g) x.open = false; }); }));
  }

  /* Inntoning: det som ikke er på skjermen ved lasting, toner inn når det kommer fram */
  const inn = document.querySelectorAll(
    '.seksjon-topp, .tj-kort, .innledning-rad > *, .inneklima-tekst, .luftsjekk, .forskjell-tekst, .forskjell .glider, .utsagn-tekst, .utsagn-ingress, .utsagn-bunn, ' +
    '.befaring-tekst, .befaring-bilde, .om-bilde, .om-tekst, .anm, .art-kort, .sporsmal h2, .sp-liste, .kontakt-info, .skjema, ' +
    '.punkter-rad > *, .tekstdel .ramme, .priser-rad > *, .liten-tj, .anmeldelser h2'
  );
  if ('IntersectionObserver' in window) {
    const grupper = new Map();
    inn.forEach((el) => {
      if (el.getBoundingClientRect().top < window.innerHeight) return; /* allerede synlig: ikke skjul (blinker) */
      el.setAttribute('data-inn', '');
      const n = grupper.get(el.parentElement) || 0;
      grupper.set(el.parentElement, n + 1);
      if (n) el.style.setProperty('--d', Math.min(n, 4) * 0.08 + 's');
    });
    const io = new IntersectionObserver((rader) => {
      rader.forEach((r) => { if (r.isIntersecting) { r.target.classList.add('inne'); io.unobserve(r.target); } });
    }, { rootMargin: '0px 0px -8% 0px', threshold: 0.06 });
    document.querySelectorAll('[data-inn]').forEach((el) => io.observe(el));
  }

  /* Ring og befaring nederst på mobil når man har rullet forbi toppen, men ikke ved kontaktskjemaet */
  const linje = document.querySelector('.mobillinje');
  if (linje) {
    const kontakt = document.getElementById('kontakt');
    let iKontakt = false;
    const oppdater = () => linje.classList.toggle('vis', window.scrollY > 520 && !iKontakt);
    window.addEventListener('scroll', oppdater, { passive: true });
    if (kontakt && 'IntersectionObserver' in window) {
      new IntersectionObserver(([r]) => { iKontakt = r.isIntersecting; oppdater(); }, { threshold: 0.1 }).observe(kontakt);
    }
    oppdater();
  }

  /* Prosjektraden på forsiden: pilene blar én skjermbredde */
  const rad = document.querySelector('.galleri-rad');
  document.querySelectorAll('.rad-pil').forEach((p) => p.addEventListener('click', () => {
    if (rad) rad.scrollBy({ left: Number(p.dataset.rad) * rad.clientWidth * 0.8, behavior: 'smooth' });
  }));

  /* Kartet hentes fra Google først når man trykker (ellers ingen informasjonskapsler fra Google) */
  document.querySelectorAll('.kart').forEach((k) => {
    const b = k.querySelector('.kart-knapp');
    if (!b) return;
    b.addEventListener('click', () => {
      const f = document.createElement('iframe');
      f.src = k.dataset.kart;
      f.title = 'Kart over Ørsta';
      f.loading = 'lazy';
      f.referrerPolicy = 'no-referrer-when-downgrade';
      k.replaceChildren(f);
    });
  });

  /* Lysboks for prosjektbildene */
  const boks = document.querySelector('.lysboks');
  const bilder = [...document.querySelectorAll('.g-bilde')];
  if (boks && bilder.length && typeof boks.showModal === 'function') {
    const img = boks.querySelector('img');
    let i = 0;
    const vis = (n) => {
      i = (n + bilder.length) % bilder.length;
      const a = bilder[i];
      img.src = a.getAttribute('href');
      img.alt = a.querySelector('img').alt;
      img.width = +a.dataset.b || 0;
      img.height = +a.dataset.h || 0;
    };
    bilder.forEach((a, n) => a.addEventListener('click', (e) => { e.preventDefault(); vis(n); boks.showModal(); }));
    boks.querySelector('.lb-lukk').addEventListener('click', () => boks.close());
    boks.querySelector('.lb-forrige').addEventListener('click', () => vis(i - 1));
    boks.querySelector('.lb-neste').addEventListener('click', () => vis(i + 1));
    boks.addEventListener('click', (e) => { if (e.target === boks) boks.close(); });
    boks.addEventListener('keydown', (e) => {
      if (e.key === 'ArrowLeft') vis(i - 1);
      if (e.key === 'ArrowRight') vis(i + 1);
    });
    let x0 = null;
    boks.addEventListener('touchstart', (e) => { x0 = e.touches[0].clientX; }, { passive: true });
    boks.addEventListener('touchend', (e) => {
      if (x0 === null) return;
      const dx = e.changedTouches[0].clientX - x0;
      if (Math.abs(dx) > 40) vis(dx < 0 ? i + 1 : i - 1);
      x0 = null;
    }, { passive: true });
  }

  /* Før/etter-glideren */
  document.querySelectorAll('.glider').forEach((g) => {
    const r = g.querySelector('input[type=range]');
    if (!r) return;
    const sett = () => g.style.setProperty('--pos', r.value + '%');
    r.addEventListener('input', sett);
    sett();
  });

  /* Luftsjekken på forsiden: ett spørsmål om gangen (laget for mobil) */
  const ls = document.getElementById('luftsjekk');
  if (ls) {
    const sp = [...ls.querySelectorAll('.ls-sp')];
    const streker = [...ls.querySelectorAll('.ls-fremdrift i')];
    const res = ls.querySelector('.ls-resultat');
    const tilbake = ls.querySelector('.ls-tilbake');
    const svar = sp.map(() => null);
    let her = 0;
    let venter = 0;

    const vis = (n, fokus) => {
      her = n;
      sp.forEach((li, i) => {
        li.classList.toggle('her', i === n);
        li.classList.toggle('forbi', i < n);
        li.setAttribute('aria-hidden', String(i !== n));
        li.querySelectorAll('button').forEach((b) => { b.tabIndex = i === n ? 0 : -1; });
      });
      streker.forEach((s, i) => {
        s.classList.toggle('ferdig', svar[i] !== null && i < n);
        s.classList.toggle('ja', svar[i] === 'ja');
        s.classList.toggle('her', i === n);
      });
      tilbake.hidden = n === 0;
      if (fokus) {
        const b = sp[n] && sp[n].querySelector('button[aria-pressed="true"]') || (sp[n] && sp[n].querySelector('button'));
        if (b) b.focus({ preventScroll: true });
      }
    };

    const resultat = () => {
      const ja = svar.filter((x) => x === 'ja').length;
      streker.forEach((s, i) => { s.classList.add('ferdig'); s.classList.toggle('ja', svar[i] === 'ja'); s.classList.remove('her'); });
      const [dom, tekst] = ja === 0
        ? ['Det høres bra ut.', 'Ingen av tegnene passet. Husk at filteret må byttes jevnlig. Med en filteravtale minner jeg deg på det.']
        : ja <= 2
          ? ['Det kan være lurt å få anlegget sett på.', 'Du svarte ja på ' + ja + ' av 5. Service eller kanalrens med innregulering kan være nok. På en gratis befaring får du et ærlig svar.']
          : ['Anlegget bør ses på.', 'Du svarte ja på ' + ja + ' av 5. Bestill en gratis befaring, så får du et ærlig svar på hva som trengs, og et tydelig tilbud.'];
      res.querySelector('.ls-dom').textContent = dom;
      res.querySelector('.ls-tekst').textContent = tekst;
      const funn = res.querySelector('.ls-funn');
      funn.replaceChildren(...sp.filter((_, i) => svar[i] === 'ja').map((li) => {
        const el = document.createElement('li');
        el.append(li.querySelector('.ls-ikon').cloneNode(true));
        const navn = document.createElement('b');
        navn.textContent = li.dataset.navn;
        const hva = document.createElement('span');
        hva.textContent = li.dataset.hva;
        el.append(navn, hva);
        return el;
      }));
      funn.hidden = ja === 0;
      /* Måleren: 0 ja = midt i «bra», 1–2 = «bør sjekkes», 3–5 = «bør ses på» */
      const pos = [10, 40, 56, 74, 86, 94][ja];
      res.style.setProperty('--pos', '0%');
      ls.classList.add('ferdig');
      tilbake.hidden = true;
      res.hidden = false;
      requestAnimationFrame(() => requestAnimationFrame(() => res.querySelector('.ls-merke').style.setProperty('--pos', pos + '%')));
      const valgte = sp.filter((_, i) => svar[i] === 'ja').map((li) => li.dataset.navn.toLowerCase());
      res.dataset.melding = 'Luftsjekken: ja på ' + ja + ' av 5' + (valgte.length ? ' (' + valgte.join(', ') + ')' : '') + '. Jeg vil gjerne ha en gratis befaring.';
      res.focus({ preventScroll: true });
      const r = ls.getBoundingClientRect();
      if (r.top < 0 || r.top > window.innerHeight * 0.4) window.scrollBy({ top: r.top - 90, behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
    };

    sp.forEach((li, i) => li.querySelectorAll('button').forEach((b) => b.addEventListener('click', () => {
      li.querySelectorAll('button').forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
      svar[i] = b.dataset.svar;
      if (navigator.vibrate) { try { navigator.vibrate(8); } catch (e) { /* ikke støttet */ } }
      clearTimeout(venter);
      venter = setTimeout(() => (i + 1 < sp.length ? vis(i + 1, true) : resultat()), 280);
    })));
    tilbake.addEventListener('click', () => { clearTimeout(venter); if (her > 0) vis(her - 1, true); });
    ls.querySelector('.ls-igjen').addEventListener('click', () => {
      svar.fill(null);
      sp.forEach((li) => li.querySelectorAll('button').forEach((x) => x.setAttribute('aria-pressed', 'false')));
      res.hidden = true;
      res.querySelector('.ls-merke').style.setProperty('--pos', '0%');
      ls.classList.remove('ferdig');
      streker.forEach((s) => s.classList.remove('ferdig', 'ja'));
      vis(0, true);
    });
    ls.querySelector('.ls-befaring').addEventListener('click', () => {
      const f = document.getElementById('skjema');
      if (f && res.dataset.melding) {
        f.melding.value = res.dataset.melding;
        if (f.tjeneste) f.tjeneste.value = 'Befaring';
      }
    });
    vis(0, false);
  }

  /* Kontaktskjema (Web3Forms). Henvendelsen går til e-posten som er registrert på nøkkelen. */
  const W3F_KEY = '81f9b353-00c0-407b-8bd6-ff39ca14903a';
  const skjema = document.getElementById('skjema');
  if (skjema) {
    const status = skjema.querySelector('.skjema-status');
    const takk = skjema.parentElement.querySelector('.skjema-takk');
    if (takk) takk.querySelector('.takk-ny').addEventListener('click', () => { takk.hidden = true; skjema.hidden = false; skjema.navn.focus(); });
    const send = skjema.querySelector('button[type="submit"]');
    skjema.addEventListener('submit', async (e) => {
      e.preventDefault();
      status.className = 'skjema-status';
      const navn = skjema.navn.value.trim();
      const tlf = skjema.telefon.value.trim();
      if (!navn || !tlf) {
        status.textContent = 'Skriv inn navn og telefonnummer, så ringer jeg deg.';
        status.classList.add('feil');
        (navn ? skjema.telefon : skjema.navn).focus();
        return;
      }
      const tekst = send.textContent;
      send.disabled = true;
      send.textContent = 'Sender …';
      const data = new FormData(skjema);
      data.append('access_key', W3F_KEY);
      data.append('from_name', 'Nettsiden til Boska Ventilasjon');
      try {
        const res = await fetch('https://api.web3forms.com/submit', { method: 'POST', body: data });
        const json = await res.json();
        if (!json.success) throw new Error(json.message);
        const fornavn = navn.split(/\s+/)[0];
        skjema.reset();
        status.textContent = '';
        if (takk) {
          takk.querySelector('.takk-tittel').textContent = 'Takk for henvendelsen, ' + fornavn + '!';
          skjema.hidden = true;
          takk.hidden = false;
          takk.focus({ preventScroll: true });
          const r = takk.getBoundingClientRect();
          if (r.top < 0 || r.top > window.innerHeight * 0.5) window.scrollBy({ top: r.top - 90, behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
        } else {
          status.textContent = 'Takk! Jeg tar kontakt så snart jeg kan, vanligvis samme dag.';
          status.classList.add('ok');
        }
      } catch (err) {
        status.textContent = 'Noe gikk galt. Ring meg på 941 68 653, eller send e-post til post@boskavent.no.';
        status.classList.add('feil');
      } finally {
        send.disabled = false;
        send.textContent = tekst;
      }
    });
  }
})();
