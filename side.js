/* Boska Ventilasjon */
(() => {
  'use strict';
  document.documentElement.classList.add('js');

  /* Meny på mobil */
  const knapp = document.querySelector('.meny-knapp');
  const meny = document.getElementById('mobilmeny');
  if (knapp && meny) {
    const sett = (apen) => {
      knapp.setAttribute('aria-expanded', String(apen));
      knapp.setAttribute('aria-label', apen ? 'Lukk meny' : 'Åpne meny');
      meny.classList.toggle('apen', apen);
    };
    knapp.addEventListener('click', () => sett(knapp.getAttribute('aria-expanded') !== 'true'));
    meny.addEventListener('click', (e) => { if (e.target.closest('a')) sett(false); });
  }

  /* Inntoning: kort, bilder og overskrifter toner inn når de kommer i bildet */
  const inn = document.querySelectorAll(
    '.seksjon-topp, .tj-kort, .befaring-tekst, .befaring-bilde, .om-bilde, .om-tekst, .anm, .prisliste > div, .priser-tekst, .sporsmal h2, .sp-liste, .kontakt-info, .skjema, .anmeldelser h2, .leverer-liste li'
  );
  if ('IntersectionObserver' in window) {
    const grupper = new Map();
    const synligNa = (el) => el.getBoundingClientRect().top < window.innerHeight;
    inn.forEach((el) => {
      if (synligNa(el)) return; /* allerede på skjermen: ikke skjul og ton inn (blinker) */
      el.setAttribute('data-inn', '');
      const forelder = el.parentElement;
      const n = grupper.get(forelder) || 0;
      grupper.set(forelder, n + 1);
      if (n) el.style.setProperty('--d', Math.min(n, 4) * 0.08 + 's');
    });
    const io = new IntersectionObserver((rader) => {
      rader.forEach((r) => { if (r.isIntersecting) { r.target.classList.add('inne'); io.unobserve(r.target); } });
    }, { rootMargin: '0px 0px -8% 0px', threshold: 0.08 });
    document.querySelectorAll('[data-inn]').forEach((el) => io.observe(el));
  }

  /* Ring/befaring nederst på mobil, når toppen er passert */
  const linje = document.querySelector('.mobillinje');
  const helt = document.querySelector('.helt');
  const kontakt = document.getElementById('kontakt');
  if (linje && helt && 'IntersectionObserver' in window) {
    let forbiToppen = false;
    let iKontakt = false;
    const oppdater = () => linje.classList.toggle('vis', forbiToppen && !iKontakt);
    new IntersectionObserver(([r]) => { forbiToppen = !r.isIntersecting && r.boundingClientRect.top < 0; oppdater(); }).observe(helt);
    if (kontakt) new IntersectionObserver(([r]) => { iKontakt = r.isIntersecting; oppdater(); }, { threshold: 0.15 }).observe(kontakt);
  }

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

  /* Kontaktskjema (Web3Forms). Henvendelsen går til e-posten som er registrert på nøkkelen. */
  const W3F_KEY = '81f9b353-00c0-407b-8bd6-ff39ca14903a';
  const skjema = document.getElementById('skjema');
  if (skjema) {
    const status = skjema.querySelector('.skjema-status');
    const send = skjema.querySelector('button[type="submit"]');
    skjema.addEventListener('submit', async (e) => {
      e.preventDefault();
      status.className = 'skjema-status';
      const navn = skjema.navn.value.trim();
      const tlf = skjema.telefon.value.trim();
      if (!navn || !tlf) {
        status.textContent = 'Skriv inn navn og telefonnummer, så ringer vi deg.';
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
        skjema.reset();
        status.textContent = 'Takk! Vi tar kontakt så snart vi kan, vanligvis samme dag.';
        status.classList.add('ok');
      } catch (err) {
        status.textContent = 'Noe gikk galt. Ring oss på 941 68 653, eller send e-post til post@boskavent.no.';
        status.classList.add('feil');
      } finally {
        send.disabled = false;
        send.textContent = tekst;
      }
    });
  }
})();
