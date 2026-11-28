(function () {
  'use strict';

  /* ── Chatvinduet til Boska Ventilasjon ───────────────────────
     Bygd etter mønsteret i Index-chatten: et hjemmebilde med Tommy og
     svartiden, to valg (KI-assistenten eller melding til Tommy),
     snarveier og faner nederst. Det som er Boskas eget: Luftsjekken,
     fem raske spørsmål om ventilasjonen som ender i et råd.
     KI-svarene kommer fra /api/chat (Cloudflare Pages Function).
     Meldinger går via Web3Forms til adressen som er registrert på nøkkelen.
     Alle id-er og klasser har prefikset bv- så ingenting kolliderer med side.css.
  ────────────────────────────────────────────────────────── */

  const API_URL = '/api/chat';
  const STORE_KEY = 'bv-historikk-v1';
  const VIEW_KEY = 'bv-visning-v1';
  const MAX_HISTORY = 24;
  const REQUEST_TIMEOUT_MS = 60000;
  const PHONE_DISPLAY = '941 68 653';
  const PHONE_TEL = '+4794168653';
  const EMAIL = 'post@boskavent.no';
  const W3F_KEY = '81f9b353-00c0-407b-8bd6-ff39ca14903a';
  const W3F_URL = 'https://api.web3forms.com/submit';

  const STARTERS = ['Hva koster kanalrens?', 'Hvilke områder dekker dere?', 'Hva er en filteravtale?'];
  const LUFT = [
    'Føles luften tung eller innestengt?',
    'Blir det dugg på innsiden av vinduene?',
    'Blir lukt hengende igjen etter matlaging eller dusjing?',
    'Bråker anlegget mer enn før?',
    'Er du usikker på når filteret sist ble byttet?',
  ];

  const I = {
    lukk: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6 6 18M6 6l12 12"/></svg>',
    tilbake: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 18l-6-6 6-6"/></svg>',
    pil: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>',
    send: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 19V5M6 11l6-6 6 6"/></svg>',
    hjem: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 11.5 12 5l8 6.5V19a1 1 0 0 1-1 1h-4.5v-5h-5v5H5a1 1 0 0 1-1-1z"/></svg>',
    prat: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M21 12a8 8 0 0 1-11.6 7.1L4 20.5l1.4-4.9A8 8 0 1 1 21 12z"/></svg>',
    brev: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3.5" y="5.5" width="17" height="13" rx="2.5"/><path d="m4.5 7.5 7.5 6 7.5-6"/></svg>',
    luft: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 8h10a3 3 0 1 0-3-3M3 12h15a3 3 0 1 1-3 3M3 16h7"/></svg>',
    ring: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.8 19.8 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.8 19.8 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72c.13.96.36 1.9.7 2.81a2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45c.91.34 1.85.57 2.81.7A2 2 0 0 1 22 16.92z"/></svg>',
    kalender: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="4" y="5.5" width="16" height="14" rx="2.5"/><path d="M8 3.5v4M16 3.5v4M4 10h16"/></svg>',
    lapp: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 3.5h7l4 4V20a.5.5 0 0 1-.5.5h-10A.5.5 0 0 1 7 20z"/><path d="M14 3.5V8h4M10 12h5M10 15.5h5"/></svg>',
  };
  const TOMMY = '<img src="/bilder/tommy-ansikt.webp" alt="" width="240" height="240">';

  let history = [];
  let busy = false;

  function loadHistory() {
    try {
      const raw = sessionStorage.getItem(STORE_KEY);
      const parsed = raw ? JSON.parse(raw) : [];
      if (Array.isArray(parsed)) history = parsed.slice(-MAX_HISTORY);
    } catch { history = []; }
  }
  function saveHistory() {
    if (history.length > MAX_HISTORY) history = history.slice(-MAX_HISTORY);
    try { sessionStorage.setItem(STORE_KEY, JSON.stringify(history)); } catch {}
  }

  /* Modellsvar: alt escapes først, så enkel markdown og klikkbare lenker */
  function escapeHtml(s) {
    return s.replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  }
  function formatMessage(text) {
    const bitar = [];
    const gjem = (h) => { bitar.push(h); return '\u0000' + (bitar.length - 1) + '\u0000'; };
    let h = escapeHtml(text);
    h = h.replace(/\*\*([^*\n]+)\*\*/g, '<strong>$1</strong>');
    h = h.replace(/\[([^\]\n]+)\]\(((?:https?:\/\/|\/|mailto:|tel:)[^\s)]+)\)/g, (_, t, href) =>
      gjem('<a href="' + href + '"' + (/^https?:/.test(href) ? ' target="_blank" rel="noopener"' : '') + '>' + t + '</a>'));
    h = h.replace(/([a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,})/gi, (e) => gjem('<a href="mailto:' + e + '">' + e + '</a>'));
    h = h.replace(/(\+47[\s ]?)?(\d{3})[\s ]?(\d{2})[\s ]?(\d{3})\b/g, (m, p, a, b, c) =>
      gjem('<a href="tel:+47' + a + b + c + '">' + m + '</a>'));
    h = h.replace(/\u0000(\d+)\u0000/g, (_, i) => bitar[+i]);
    return h.replace(/\n/g, '<br>');
  }

  function bygg() {
    const bubble = document.createElement('button');
    bubble.id = 'bv-boble';
    bubble.type = 'button';
    bubble.setAttribute('aria-label', 'Åpne chat');
    bubble.setAttribute('aria-expanded', 'false');
    bubble.setAttribute('aria-controls', 'bv-vindu');
    bubble.innerHTML = '<span class="bv-ikon-prat">' + I.prat + '</span><span class="bv-ikon-lukk">' + I.lukk + '</span>';

    const win = document.createElement('div');
    win.id = 'bv-vindu';
    win.setAttribute('role', 'dialog');
    win.setAttribute('aria-label', 'Chat med Boska Ventilasjon');
    win.innerHTML = `
      <div class="bv-visning bv-hjem" data-visning="hjem">
        <div class="bv-topp">
          <div class="bv-topp-rad">
            <span class="bv-merke">Boska Ventilasjon</span>
            <button type="button" class="bv-lukk" aria-label="Lukk chat">${I.lukk}</button>
          </div>
          <span class="bv-ansikt bv-ansikt-stor">${TOMMY}</span>
          <p class="bv-hei">Hei! Hva kan vi hjelpe deg med?</p>
          <p class="bv-svartid">Tommy svarer som regel samme dag</p>
          <span class="bv-luftstrek" aria-hidden="true"></span>
        </div>
        <div class="bv-kort-liste">
          <button type="button" class="bv-kort bv-kort-hoved" data-til="ki">
            <span class="bv-kort-tekst"><strong>Spør assistenten</strong><span>Priser, tjenester og område. Svar med en gang.</span></span>
            <span class="bv-kort-pil">${I.pil}</span>
          </button>
          <button type="button" class="bv-kort" data-til="melding">
            <span class="bv-ansikt">${TOMMY}</span>
            <span class="bv-kort-tekst"><strong>Send melding til Tommy</strong><span>Legg igjen nummeret, så ringer han deg.</span></span>
            <span class="bv-kort-pil">${I.pil}</span>
          </button>
          <button type="button" class="bv-kort bv-kort-luft" data-til="luft">
            <span class="bv-kort-ikon">${I.luft}</span>
            <span class="bv-kort-tekst"><strong>Ta luftsjekken</strong><span>Fem raske spørsmål om ventilasjonen din.</span></span>
            <span class="bv-kort-pil">${I.pil}</span>
          </button>
          <nav class="bv-snarveier" aria-label="Snarveier">
            <a href="/kontakt">${I.kalender}<span>Bestill gratis befaring</span>${I.pil}</a>
            <a href="tel:${PHONE_TEL}">${I.ring}<span>Ring ${PHONE_DISPLAY}</span>${I.pil}</a>
            <a href="/artikler/hva-koster-kanalrens">${I.lapp}<span>Hva koster kanalrens?</span>${I.pil}</a>
          </nav>
        </div>
      </div>

      <div class="bv-visning bv-ki" data-visning="ki">
        <div class="bv-hode">
          <button type="button" class="bv-tilbake" data-til="hjem" aria-label="Tilbake">${I.tilbake}</button>
          <span class="bv-hode-merke">${I.prat}</span>
          <span class="bv-hode-tekst"><strong>Boska-assistenten</strong><span>KI. Svarer ut fra det som står på nettsiden.</span></span>
          <button type="button" class="bv-lukk" aria-label="Lukk chat">${I.lukk}</button>
        </div>
        <div id="bv-meldinger" aria-live="polite"></div>
        <div id="bv-forslag"></div>
        <button type="button" class="bv-menneske" data-til="melding"><span class="bv-ansikt bv-ansikt-liten">${TOMMY}</span>Vil du heller snakke med Tommy?</button>
        <form id="bv-skriv" autocomplete="off">
          <input id="bv-input" type="text" maxlength="1000" placeholder="Skriv et spørsmål" aria-label="Skriv en melding">
          <button id="bv-send" type="submit" aria-label="Send">${I.send}</button>
        </form>
        <p class="bv-fot">Samtalen slettes når du lukker fanen. <a href="/personvern">Personvern</a></p>
      </div>

      <div class="bv-visning bv-melding" data-visning="melding">
        <div class="bv-hode">
          <button type="button" class="bv-tilbake" data-til="hjem" aria-label="Tilbake">${I.tilbake}</button>
          <span class="bv-ansikt bv-ansikt-hode">${TOMMY}</span>
          <span class="bv-hode-tekst"><strong>Tommy Boska</strong><span>Svarer som regel samme dag</span></span>
          <button type="button" class="bv-lukk" aria-label="Lukk chat">${I.lukk}</button>
        </div>
        <form class="bv-skjema" novalidate>
          <input type="checkbox" name="botcheck" class="bv-gjerde" tabindex="-1" autocomplete="off" aria-hidden="true">
          <label>Navn<input name="navn" required autocomplete="name"></label>
          <label>Telefon<input name="telefon" type="tel" required autocomplete="tel" inputmode="tel"></label>
          <label><span>Hva gjelder det? <em>valgfritt</em></span><textarea name="melding" rows="4"></textarea></label>
          <p class="bv-feil" hidden></p>
          <button type="submit" class="bv-send-melding">Send til Tommy ${I.send}</button>
          <p class="bv-fot">Vi bruker opplysningene bare til å ringe deg tilbake.</p>
        </form>
        <div class="bv-takk" hidden>
          <span class="bv-ansikt bv-ansikt-stor">${TOMMY}</span>
          <h3>Takk! Tommy har fått beskjeden.</h3>
          <p>Han ringer deg så snart han kan, vanligvis samme dag.</p>
          <button type="button" class="bv-kort bv-kort-enkel" data-til="hjem"><span class="bv-kort-tekst"><strong>Tilbake til start</strong></span><span class="bv-kort-pil">${I.pil}</span></button>
        </div>
      </div>

      <div class="bv-visning bv-luft" data-visning="luft">
        <div class="bv-hode">
          <button type="button" class="bv-tilbake" data-til="hjem" aria-label="Tilbake">${I.tilbake}</button>
          <span class="bv-hode-merke">${I.luft}</span>
          <span class="bv-hode-tekst"><strong>Luftsjekken</strong><span>Fem spørsmål. Tar et halvt minutt.</span></span>
          <button type="button" class="bv-lukk" aria-label="Lukk chat">${I.lukk}</button>
        </div>
        <div class="bv-luft-fremdrift" aria-hidden="true"><span></span></div>
        <div class="bv-luft-innhold"></div>
      </div>

      <nav class="bv-faner" aria-label="Chat">
        <button type="button" data-til="hjem">${I.hjem}<span>Start</span></button>
        <button type="button" data-til="ki">${I.prat}<span>Spør</span></button>
        <button type="button" data-til="melding">${I.brev}<span>Melding</span></button>
        <button type="button" data-til="luft">${I.luft}<span>Luftsjekk</span></button>
      </nav>`;
    document.body.appendChild(win);
    document.body.appendChild(bubble);
    return { bubble, win };
  }

  function addBubble(el, html, who) {
    const m = document.createElement('div');
    m.className = 'bv-msg' + (who === 'user' ? ' bv-bruker' : '');
    const b = document.createElement('div');
    b.className = 'bv-tekst';
    b.innerHTML = html;
    m.appendChild(b);
    el.appendChild(m);
    el.scrollTop = el.scrollHeight;
    return b;
  }

  async function streamChat(payload, signal, onText) {
    const res = await fetch(API_URL, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload), signal });
    if (!res.ok || !res.body) throw new Error('HTTP ' + res.status);
    const reader = res.body.getReader();
    const dec = new TextDecoder();
    let buf = '';
    let lead = null;
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      buf += dec.decode(value, { stream: true });
      const lines = buf.split('\n');
      buf = lines.pop();
      for (const line of lines) {
        if (!line.startsWith('data: ')) continue;
        let ev;
        try { ev = JSON.parse(line.slice(6)); } catch { continue; }
        if (ev.type === 'content_block_delta' && ev.delta && ev.delta.type === 'text_delta') onText(ev.delta.text);
        else if (ev.type === 'br_lead' && ev.lead && ev.tool_use) lead = ev;
        else if (ev.type === 'error') throw new Error(ev.error && ev.error.message);
      }
    }
    return lead;
  }

  async function w3f(felter) {
    const data = new FormData();
    data.append('access_key', W3F_KEY);
    Object.entries(felter).forEach(([k, v]) => data.append(k, v));
    try {
      const res = await fetch(W3F_URL, { method: 'POST', body: data });
      const json = await res.json();
      return !!(res.ok && json && json.success);
    } catch { return false; }
  }

  function init() {
    const { bubble, win } = bygg();
    const meldinger = win.querySelector('#bv-meldinger');
    const forslag = win.querySelector('#bv-forslag');
    const skriv = win.querySelector('#bv-skriv');
    const input = win.querySelector('#bv-input');
    const sendBtn = win.querySelector('#bv-send');
    const skjema = win.querySelector('.bv-skjema');
    const takk = win.querySelector('.bv-takk');
    const luftInnhold = win.querySelector('.bv-luft-innhold');
    const luftStrek = win.querySelector('.bv-luft-fremdrift span');
    const desktop = () => window.matchMedia('(min-width: 481px)').matches;
    let visning = 'hjem';
    try { visning = sessionStorage.getItem(VIEW_KEY) || 'hjem'; } catch {}
    let kiTegnet = false;

    function vis(ny) {
      visning = ny;
      win.dataset.visning = ny;
      try { sessionStorage.setItem(VIEW_KEY, ny); } catch {}
      win.querySelectorAll('.bv-faner button').forEach((b) => b.setAttribute('aria-current', b.dataset.til === ny ? 'page' : 'false'));
      if (ny === 'ki') { tegnKi(); if (desktop()) input.focus(); }
      if (ny === 'luft') startLuft();
      if (ny === 'melding' && desktop()) setTimeout(() => skjema.navn && skjema.navn.focus(), 60);
    }

    function tegnKi() {
      if (kiTegnet) return;
      kiTegnet = true;
      addBubble(meldinger, 'Hei! Spør meg om priser, tjenester, område eller befaring, så svarer jeg med en gang.', 'bot');
      if (!history.length) visForslag();
      history.forEach((m) => addBubble(meldinger, m.role === 'user' ? escapeHtml(m.content) : formatMessage(m.content), m.role === 'user' ? 'user' : 'bot'));
    }
    function visForslag() {
      forslag.innerHTML = '';
      STARTERS.forEach((t) => {
        const b = document.createElement('button');
        b.type = 'button'; b.className = 'bv-forslag-knapp'; b.textContent = t;
        b.addEventListener('click', () => send(t));
        forslag.appendChild(b);
      });
    }

    async function send(text) {
      text = text.trim();
      if (busy || !text) return;
      busy = true;
      forslag.innerHTML = '';
      input.disabled = true; sendBtn.disabled = true;
      addBubble(meldinger, escapeHtml(text), 'user');
      history.push({ role: 'user', content: text });
      saveHistory();
      const skriver = addBubble(meldinger, '<span class="bv-prikk"></span><span class="bv-prikk"></span><span class="bv-prikk"></span>', 'bot');
      skriver.classList.add('bv-skriver');
      let svar = '';
      let svarBoble = null;
      const ctrl = new AbortController();
      const timer = setTimeout(() => ctrl.abort(), REQUEST_TIMEOUT_MS);
      const onText = (t) => {
        svar += t;
        if (!svarBoble) { skriver.parentElement.remove(); svarBoble = addBubble(meldinger, '', 'bot'); }
        svarBoble.innerHTML = formatMessage(svar);
        meldinger.scrollTop = meldinger.scrollHeight;
      };
      try {
        const lead = await streamChat({ messages: history }, ctrl.signal, onText);
        if (lead) {
          const ok = await w3f({
            subject: 'Kunde vil bli ringt opp (fra chatten på nettsiden)', from_name: 'Chatten til Boska Ventilasjon',
            Navn: lead.lead.namn, Telefon: lead.lead.telefon, 'Hva det gjelder': lead.lead.melding, 'Utdrag fra samtalen': lead.lead.transcript || '',
          });
          if (svar && !/\s$/.test(svar)) onText(' ');
          try {
            await streamChat({ messages: history, continuation: { text: lead.text, tool_use: lead.tool_use, ok } }, ctrl.signal, onText);
          } catch {
            onText(ok ? 'Beskjeden er sendt til Tommy. Han tar kontakt så snart han kan.' : 'Beskjeden ble dessverre ikke sendt. Ring oss på ' + PHONE_DISPLAY + ' eller send e-post til ' + EMAIL + '.');
          }
        }
        if (!svar) throw new Error('Tomt svar');
        history.push({ role: 'assistant', content: svar });
        saveHistory();
      } catch {
        if (skriver.parentElement) skriver.parentElement.remove();
        if (svarBoble) svarBoble.parentElement.remove();
        if (history.length && history[history.length - 1].role === 'user') { history.pop(); saveHistory(); }
        addBubble(meldinger, 'Jeg fikk ikke kontakt akkurat nå. Ring oss på <a href="tel:' + PHONE_TEL + '">' + PHONE_DISPLAY + '</a>, eller send melding til Tommy.', 'bot');
      } finally {
        clearTimeout(timer);
        busy = false; input.disabled = false; sendBtn.disabled = false;
        if (desktop()) input.focus();
      }
    }

    /* Luftsjekken */
    let svarene = [];
    function startLuft() { svarene = []; tegnLuft(); }
    function tegnLuft() {
      const n = svarene.length;
      luftStrek.style.width = (n / LUFT.length) * 100 + '%';
      if (n < LUFT.length) {
        luftInnhold.innerHTML = `
          <p class="bv-luft-teller">Spørsmål ${n + 1} av ${LUFT.length}</p>
          <p class="bv-luft-sporsmal">${LUFT[n]}</p>
          <div class="bv-luft-valg">
            <button type="button" data-svar="ja">Ja</button>
            <button type="button" data-svar="nei">Nei</button>
          </div>`;
        luftInnhold.querySelectorAll('[data-svar]').forEach((b) => b.addEventListener('click', () => { svarene.push(b.dataset.svar === 'ja'); tegnLuft(); }));
        return;
      }
      const ja = svarene.filter(Boolean).length;
      const [tittel, tekst] = ja === 0
        ? ['Det høres bra ut.', 'Ingen av tegnene passet. Husk at filteret må byttes jevnlig. Med en filteravtale minner vi deg på det.']
        : ja <= 2
          ? ['Det kan være lurt å få anlegget sett på.', 'Du svarte ja på ' + ja + ' av 5. Service eller kanalrens med innregulering kan være nok. På en gratis befaring får du et ærlig svar.']
          : ['Anlegget bør ses på.', 'Du svarte ja på ' + ja + ' av 5. Bestill en gratis befaring, så får du et ærlig svar på hva som trengs, og et tydelig tilbud.'];
      luftInnhold.innerHTML = `
        <p class="bv-luft-teller">Resultat</p>
        <p class="bv-luft-sporsmal">${tittel}</p>
        <p class="bv-luft-tekst">${tekst}</p>
        <div class="bv-luft-handling">
          <button type="button" class="bv-send-melding" data-befaring>Be Tommy ringe meg ${I.pil}</button>
          <a href="/artikler/tegn-pa-at-ventilasjonen-trenger-service">Les mer om tegnene</a>
          <button type="button" class="bv-lenkeknapp" data-pa-nytt>Ta sjekken på nytt</button>
        </div>`;
      luftInnhold.querySelector('[data-befaring]').addEventListener('click', () => {
        const valgte = LUFT.filter((_, i) => svarene[i]);
        skjema.melding.value = 'Luftsjekken: ja på ' + ja + ' av 5' + (valgte.length ? ': ' + valgte.map((q) => q.replace('?', '').toLowerCase()).join('; ') : '') + '. Jeg vil gjerne ha en gratis befaring.';
        vis('melding');
      });
      luftInnhold.querySelector('[data-pa-nytt]').addEventListener('click', startLuft);
    }

    /* Melding til Tommy */
    skjema.addEventListener('submit', async (e) => {
      e.preventDefault();
      const feil = skjema.querySelector('.bv-feil');
      feil.hidden = true;
      const navn = skjema.navn.value.trim();
      const tlf = skjema.telefon.value.trim();
      if (!navn || !tlf) { feil.textContent = 'Skriv navn og telefonnummer, så ringer Tommy deg.'; feil.hidden = false; return; }
      const knapp = skjema.querySelector('.bv-send-melding');
      knapp.classList.add('sender'); knapp.disabled = true;
      const ok = await w3f({
        subject: 'Melding fra chatten på nettsiden', from_name: 'Chatten til Boska Ventilasjon',
        Navn: navn, Telefon: tlf, Melding: skjema.melding.value.trim(), botcheck: skjema.botcheck.checked ? 'on' : '',
      });
      knapp.classList.remove('sender'); knapp.disabled = false;
      if (ok) { skjema.reset(); skjema.hidden = true; takk.hidden = false; }
      else { feil.innerHTML = 'Meldingen ble ikke sendt. Ring <a href="tel:' + PHONE_TEL + '">' + PHONE_DISPLAY + '</a> eller send e-post til <a href="mailto:' + EMAIL + '">' + EMAIL + '</a>.'; feil.hidden = false; }
    });
    takk.querySelector('[data-til="hjem"]').addEventListener('click', () => { takk.hidden = true; skjema.hidden = false; vis('hjem'); });

    /* Åpne og lukke */
    function apne() {
      win.classList.add('apen'); bubble.classList.add('apen');
      bubble.setAttribute('aria-expanded', 'true'); bubble.setAttribute('aria-label', 'Lukk chat');
      document.documentElement.classList.add('bv-apen');
      vis(visning);
    }
    function lukk() {
      win.classList.remove('apen'); bubble.classList.remove('apen');
      bubble.setAttribute('aria-expanded', 'false'); bubble.setAttribute('aria-label', 'Åpne chat');
      document.documentElement.classList.remove('bv-apen');
      bubble.focus();
    }
    bubble.addEventListener('click', () => (win.classList.contains('apen') ? lukk() : apne()));
    win.addEventListener('click', (e) => {
      const til = e.target.closest('[data-til]');
      if (til && !til.closest('.bv-takk')) vis(til.dataset.til);
      if (e.target.closest('.bv-lukk')) lukk();
    });
    document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && win.classList.contains('apen')) lukk(); });
    skriv.addEventListener('submit', (e) => { e.preventDefault(); const t = input.value; input.value = ''; send(t); });
    meldinger.addEventListener('click', (e) => {
      const a = e.target.closest('a[href^="/"]');
      if (a && !desktop()) lukk();
    });
    document.querySelectorAll('[data-apne-chat]').forEach((b) => b.addEventListener('click', (e) => { e.preventDefault(); apne(); }));
    loadHistory();
    win.dataset.visning = visning;
  }

  function whenStyled(fn) {
    const link = document.querySelector('link[href*="chatbot-widget.css"]');
    if (!link || link.media === 'all' || link.media === '') { fn(); return; }
    let done = false;
    const go = () => { if (!done) { done = true; fn(); } };
    link.addEventListener('load', go, { once: true });
    setTimeout(go, 3000);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', () => whenStyled(init));
  else whenStyled(init);
})();
