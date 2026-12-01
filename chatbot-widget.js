(function () {
  'use strict';

  /* ── Chat for Boska Ventilasjon ────────────────────────────
     Widgeten snakkar med /api/chat (Cloudflare Pages Function)
     som proxyar til Anthropic-API-et og streamar svaret som SSE.
     API-nøkkelen finst berre på tenarsida.
     Historikken ligg i sessionStorage så samtalen overlever
     sidebyte, men blir nullstilt når fana blir lukka.
     Alle id-ar og klassar har prefikset br- så ingenting
     kolliderer med style.css.
  ────────────────────────────────────────────────────────── */

  const API_URL = '/api/chat';
  const STORE_KEY = 'br-history-v1';
  const MAX_HISTORY = 24;          /* same grense som tenaren */
  const REQUEST_TIMEOUT_MS = 60000;
  const PHONE_DISPLAY = '+47 941 68 653';
  const PHONE_TEL = '+4794168653';
  const EMAIL = 'post@boskavent.no';
  /* Web3Forms: same offentlege nøkkel som kontaktskjemaet i main.js.
     E-posten går til adressa som er registrert på nøkkelen (Tommy). */
  const W3F_KEY = '81f9b353-00c0-407b-8bd6-ff39ca14903a';
  const W3F_URL = 'https://api.web3forms.com/submit';

  const WELCOME =
    'Hei! Spør meg om priser, tjenester, område eller befaring, ' +
    'så svarer jeg med en gang.';
  const STARTERS = [
    'Hva koster det?',
    'Hvilke områder dekker dere?',
    'Kan jeg bestille befaring?',
  ];
  const ERROR_MSG =
    'Beklager, jeg fikk ikke kontakt med serveren akkurat nå. ' +
    'Prøv igjen om litt, eller ring oss på ' +
    '<a href="tel:' + PHONE_TEL + '">' + PHONE_DISPLAY + '</a> ' +
    'eller send e-post til <a href="mailto:' + EMAIL + '">' + EMAIL + '</a>.';

  /* Logomerket (dråpe og B) er henta ordrett frå splash-en i index.html
     og teikna med currentColor, så det blir kvitt på den blå bobla og i
     headeren utan ekstra nettverkskall. */
  /* Snakkeboble i boblen (det gamle dråpemerket fra Boska Rør er tatt bort) */
  const LOGO_SVG = '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false" style="fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round"><path d="M21 11.5a8.4 8.4 0 0 1-9 8.4 9 9 0 0 1-4-.9L3 20l1.1-4.3A8.2 8.2 0 0 1 3 11.5 8.4 8.4 0 0 1 12 3a8.4 8.4 0 0 1 9 8.5z"/></svg>';
  const MERKE = '<img src="/bilder/vifte-96.webp" alt="" width="36" height="36" style="width:36px;height:36px;border-radius:50%;display:block">';

  /* Samtalehistorikk i API-format: [{role, content}] */
  let history = [];
  let busy = false;

  function loadHistory() {
    try {
      const raw = sessionStorage.getItem(STORE_KEY);
      if (raw) {
        const parsed = JSON.parse(raw);
        if (Array.isArray(parsed)) history = parsed.slice(-MAX_HISTORY);
      }
    } catch { history = []; }
  }
  function saveHistory() {
    if (history.length > MAX_HISTORY) history = history.slice(-MAX_HISTORY);
    try { sessionStorage.setItem(STORE_KEY, JSON.stringify(history)); } catch {}
  }

  /* ── Formatering av modellsvar ─────────────────────────────
     Alt blir escapa først (XSS-vern), deretter enkel markdown:
     **feit**, [tekst](sti)-lenkjer, nakne ankerstiar, e-post og
     telefonnummer blir lenkjer. */
  function escapeHtml(s) {
    return s.replace(/[&<>"']/g, (c) => ({
      '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
    }[c]));
  }
  function formatMessage(text) {
    const bitar = [];
    const gøym = (html) => { bitar.push(html); return '\u0000' + (bitar.length - 1) + '\u0000'; };
    let html = escapeHtml(text);
    html = html.replace(/\*\*([^*\n]+)\*\*/g, '<strong>$1</strong>');
    /* [tekst](sti): berre interne stiar, https, mailto og tel */
    html = html.replace(/\[([^\]\n]+)\]\(((?:https?:\/\/|\/|mailto:|tel:)[^\s)]+)\)/g, (_, t, href) =>
      gøym('<a href="' + href + '"' + (/^https?:/.test(href) ? ' target="_blank" rel="noopener"' : '') + '>' + t + '</a>'));
    /* Naken sti (/#kontakt, /personvern) som modellen likevel skulle skrive ut */
    html = html.replace(/(^|[\s(])(\/(?:#[a-z0-9-]+|[a-z0-9-]+\.html(?:#[a-z0-9-]+)?))/g, (_, f, sti) => f + gøym('<a href="' + sti + '">klikk her</a>'));
    html = html.replace(/([a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,})/gi, (e) => gøym('<a href="mailto:' + e + '">' + e + '</a>'));
    /* +47 941 68 653 → klikkbar på mobil */
    html = html.replace(/\+47[\s ]?(\d{3})[\s ]?(\d{2})[\s ]?(\d{3})\b/g, (m, a, b, c) =>
      gøym('<a href="tel:+47' + a + b + c + '">' + m + '</a>'));
    html = html.replace(/\u0000(\d+)\u0000/g, (_, i) => bitar[+i]);
    return html.replace(/\n/g, '<br>');
  }

  /* ── Bygg DOM ───────────────────────────────────────────── */
  function buildWidget() {
    const bubble = document.createElement('button');
    bubble.id = 'br-bubble';
    bubble.type = 'button';
    bubble.setAttribute('aria-label', 'Åpne chat');
    bubble.setAttribute('aria-expanded', 'false');
    bubble.setAttribute('aria-controls', 'br-window');
    bubble.innerHTML = `
      <span class="br-icon-chat">${LOGO_SVG}</span>
      <svg class="br-icon-close" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
        <path d="M18 6 6 18M6 6l12 12"/>
      </svg>
      <span id="br-badge" class="br-hidden" aria-hidden="true"></span>`;

    const win = document.createElement('div');
    win.id = 'br-window';
    win.setAttribute('role', 'dialog');
    win.setAttribute('aria-label', 'Chat med Boska Ventilasjon');
    win.setAttribute('aria-modal', 'false');
    win.innerHTML = `
      <div id="br-header">
        <div class="br-mark">${MERKE}</div>
        <div class="br-header-info">
          <span class="br-header-name">Boska Ventilasjon</span>
          <span class="br-header-status">
            <span class="br-status-dot"></span>
            Svarer med en gang
          </span>
        </div>
        <button id="br-close" type="button" aria-label="Lukk chat">
          <svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
            <path d="M18 6 6 18M6 6l12 12"/>
          </svg>
        </button>
      </div>
      <div id="br-messages" aria-live="polite"></div>
      <div id="br-buttons"></div>
      <form id="br-inputrow" autocomplete="off">
        <input id="br-input" type="text" maxlength="1000"
               placeholder="Skriv et spørsmål …" aria-label="Skriv en melding">
        <button id="br-send" type="submit" aria-label="Send">
          <svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
            <path d="M5 12h14M13 6l6 6-6 6"/>
          </svg>
        </button>
      </form>
      <div id="br-footnote">KI-assistent. Samtalen slettes når du lukker fanen. <a href="/personvern">Personvern</a></div>`;

    document.body.appendChild(win);
    document.body.appendChild(bubble);
    return { bubble, win };
  }

  /* ── Meldingsbobler ────────────────────────────────────── */
  function addBubble(messagesEl, html, who) {
    const msg = document.createElement('div');
    msg.className = 'br-msg' + (who === 'user' ? ' br-user' : '');
    const bub = document.createElement('div');
    bub.className = 'br-bubble-msg';
    bub.innerHTML = html;
    msg.appendChild(bub);
    messagesEl.appendChild(msg);
    messagesEl.scrollTop = messagesEl.scrollHeight;
    return bub;
  }

  function addTyping(messagesEl) {
    const bub = addBubble(
      messagesEl,
      '<span class="br-dot"></span><span class="br-dot"></span><span class="br-dot"></span>',
      'bot'
    );
    bub.classList.add('br-typing');
    bub.setAttribute('aria-label', 'Skriver …');
    return bub;
  }

  function renderStarters(buttonsEl, onPick) {
    buttonsEl.innerHTML = '';
    STARTERS.forEach((label) => {
      const btn = document.createElement('button');
      btn.className = 'br-btn';
      btn.type = 'button';
      btn.textContent = label;
      btn.addEventListener('click', () => onPick(label));
      buttonsEl.appendChild(btn);
    });
  }

  /* ── Send + stream ─────────────────────────────────────── */
  async function send(text, ui) {
    text = text.trim();
    if (busy || !text) return;
    busy = true;
    ui.buttonsEl.innerHTML = '';
    ui.input.disabled = true;
    ui.sendBtn.disabled = true;

    addBubble(ui.messagesEl, escapeHtml(text), 'user');
    history.push({ role: 'user', content: text });
    saveHistory();

    const typing = addTyping(ui.messagesEl);
    let answer = '';
    let answerBubble = null;
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), REQUEST_TIMEOUT_MS);

    const onText = (t) => {
      answer += t;
      if (!answerBubble) {
        typing.remove();
        answerBubble = addBubble(ui.messagesEl, '', 'bot');
      }
      answerBubble.innerHTML = formatMessage(answer);
      ui.messagesEl.scrollTop = ui.messagesEl.scrollHeight;
    };

    try {
      const lead = await streamChat({ messages: history }, ctrl.signal, onText);

      /* Modellen vil sende beskjed til Tommy. E-posten går frå
         nettlesaren (Web3Forms tek berre imot kall frå klientsida),
         og så hentar vi stadfestinga frå modellen. */
      if (lead) {
        const ok = await sendLead(lead.lead);
        if (answer && !/\s$/.test(answer)) onText(' ');
        try {
          await streamChat(
            { messages: history, continuation: { text: lead.text, tool_use: lead.tool_use, ok } },
            ctrl.signal,
            onText
          );
        } catch {
          onText(ok
            ? 'Beskjeden er sendt til Tommy. Han tar kontakt så snart han kan.'
            : 'Beskjeden ble dessverre ikke sendt. Ring oss på ' + PHONE_DISPLAY + ' eller send e-post til ' + EMAIL + '.');
        }
      }

      if (!answer) throw new Error('Tomt svar');
      history.push({ role: 'assistant', content: answer });
      saveHistory();
    } catch (err) {
      typing.remove();
      if (answerBubble) answerBubble.remove();
      /* Rull tilbake brukarmeldinga så historikken held seg gyldig */
      if (history.length && history[history.length - 1].role === 'user') {
        history.pop();
        saveHistory();
      }
      addBubble(ui.messagesEl, ERROR_MSG, 'bot');
    } finally {
      clearTimeout(timer);
      busy = false;
      ui.input.disabled = false;
      ui.sendBtn.disabled = false;
      if (isDesktop()) ui.input.focus();
    }
  }

  /* POST til /api/chat og les SSE-straumen. Tekst går til onText etter
     kvart som han kjem. Returnerer br_lead-hendinga om tenaren sende ei,
     elles null. */
  async function streamChat(payload, signal, onText) {
    const res = await fetch(API_URL, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
      signal,
    });
    if (!res.ok || !res.body) throw new Error('HTTP ' + res.status);

    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';
    let lead = null;

    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });

      const lines = buffer.split('\n');
      buffer = lines.pop(); /* siste linje kan vere ufullstendig */

      for (const line of lines) {
        if (!line.startsWith('data: ')) continue;
        let ev;
        try { ev = JSON.parse(line.slice(6)); } catch { continue; }

        if (ev.type === 'content_block_delta' && ev.delta && ev.delta.type === 'text_delta') {
          onText(ev.delta.text);
        } else if (ev.type === 'br_lead' && ev.lead && ev.tool_use) {
          lead = ev;
        } else if (ev.type === 'error') {
          throw new Error(ev.error && ev.error.message);
        }
      }
    }
    return lead;
  }

  /* Send beskjeden til Tommy via Web3Forms, same teneste og nøkkel som
     kontaktskjemaet i main.js. Returnerer true når e-posten er sendt. */
  async function sendLead(lead) {
    const data = new FormData();
    data.append('access_key', W3F_KEY);
    data.append('subject', 'Kunde vil bli ringt opp (fra chatboten på nettsiden)');
    data.append('from_name', 'Chatboten til Boska Ventilasjon');
    data.append('Navn', lead.namn);
    data.append('Telefon', lead.telefon);
    data.append('Hva det gjelder', lead.melding);
    data.append('Utdrag fra samtalen', lead.transcript || '');
    try {
      const res = await fetch(W3F_URL, { method: 'POST', body: data });
      const json = await res.json();
      return !!(res.ok && json && json.success);
    } catch {
      return false;
    }
  }

  function isDesktop() {
    return window.matchMedia('(min-width: 481px)').matches;
  }

  /* ── Init ───────────────────────────────────────────────── */
  function init() {
    const { bubble, win } = buildWidget();
    const messagesEl = win.querySelector('#br-messages');
    const buttonsEl = win.querySelector('#br-buttons');
    const form = win.querySelector('#br-inputrow');
    const input = win.querySelector('#br-input');
    const sendBtn = win.querySelector('#br-send');
    const badge = bubble.querySelector('#br-badge');
    const ui = { messagesEl, buttonsEl, input, sendBtn };
    let opened = false;

    loadHistory();

    function renderExisting() {
      addBubble(messagesEl, WELCOME, 'bot');
      if (history.length === 0) {
        renderStarters(buttonsEl, (label) => send(label, ui));
      } else {
        history.forEach((m) => {
          addBubble(
            messagesEl,
            m.role === 'user' ? escapeHtml(m.content) : formatMessage(m.content),
            m.role === 'user' ? 'user' : 'bot'
          );
        });
      }
    }

    function open() {
      win.classList.add('br-open');
      bubble.classList.add('br-open');
      bubble.setAttribute('aria-expanded', 'true');
      badge.classList.add('br-hidden');
      /* br-open på <html> lèt CSS-en låse bakgrunnsrullinga og gøyme
         nav-en når vindauget dekkjer heile skjermen på mobil. */
      document.documentElement.classList.add('br-open');
      if (!opened) {
        opened = true;
        renderExisting();
      }
      /* Ikkje auto-fokus på mobil: fokus opnar tastaturet oppå eit vindauge
         som nett gleid inn. */
      if (isDesktop()) input.focus();
    }

    function close() {
      win.classList.remove('br-open');
      bubble.classList.remove('br-open');
      bubble.setAttribute('aria-expanded', 'false');
      document.documentElement.classList.remove('br-open');
      bubble.focus();
    }

    bubble.addEventListener('click', () => {
      win.classList.contains('br-open') ? close() : open();
    });
    win.querySelector('#br-close').addEventListener('click', close);
    document.querySelectorAll('[data-open-chat]').forEach((b) => b.addEventListener('click', open));

    /* Lenkjer til ankerpunkt på same side: rull dit med same 64px-offset
       som main.js bruker for nav-en, og lukk chatten på mobil der
       vindauget dekkjer heile sida. */
    messagesEl.addEventListener('click', (e) => {
      const a = e.target.closest('a[href^="/#"], a[href^="#"]');
      if (!a) return;
      const id = a.getAttribute('href').split('#')[1];
      const target = id && document.getElementById(id);
      if (!target) return;
      e.preventDefault();
      if (!isDesktop()) close();
      window.history.replaceState(null, '', '#' + id);
      window.scrollTo({ top: target.getBoundingClientRect().top + window.scrollY - 64, behavior: 'smooth' });
    });

    form.addEventListener('submit', (e) => {
      e.preventDefault();
      const text = input.value;
      input.value = '';
      send(text, ui);
    });

    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && win.classList.contains('br-open')) close();
    });

    setTimeout(() => {
      if (!opened) badge.classList.remove('br-hidden');
    }, 4000);
  }

  /* Stilarket blir lasta med media="print" og bytt til all ved onload,
     så det ikkje blokkerer rendering. Blir vindauget sett inn i DOM-en
     før CSS-en er framme, ligg det ustyla i sideflyten eit augneblink og
     gjev layout shift. Vent difor til stilarket er lasta. */
  function whenStyled(fn) {
    const link = document.querySelector('link[href*="chatbot-widget.css"]');
    if (!link || link.media === 'all' || link.media === '') { fn(); return; }
    let done = false;
    const go = () => { if (!done) { done = true; fn(); } };
    link.addEventListener('load', go, { once: true });
    link.addEventListener('error', go, { once: true });
    setTimeout(go, 3000); /* aldri utan chat om onload skulle utebli */
  }

  function start() { whenStyled(init); }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', start);
  } else {
    start();
  }
})();
