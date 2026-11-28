/* Cloudflare Pages Function: /api/chat
   Proxy mot Anthropic Messages API. API-nøkkelen ligg som hemmeleg
   miljøvariabel (ANTHROPIC_API_KEY) i Cloudflare Pages-dashbordet, aldri
   i klienten og aldri i denne mappa. Svaret blir streama vidare som SSE;
   widgeten parsar text_delta-hendingane. */

const MODEL = 'claude-haiku-4-5';
const MAX_TOKENS = 1024;
const MAX_MESSAGES = 24;       // meldingar per samtale sendt inn frå klienten
const MAX_CHARS = 2000;        // teikn per enkeltmelding
const MAX_TOTAL_CHARS = 12000; // teikn samla per førespurnad

const ALLOWED_ORIGINS = [
  'https://boskaror.no',
  'https://www.boskaror.no',
  'https://boskavent.no',
  'https://www.boskavent.no',
];

/* Verktøyet modellen kan kalle. Alle tre felta er påkravde, så modellen
   må ha spurt kunden før det blir sendt noko. */
const TOOLS = [
  {
    name: 'send_lead',
    description:
      'Send navn, telefonnummer og hva det gjelder til Tommy på e-post, slik at han kan ringe kunden tilbake. ' +
      'Bruk bare når kunden har oppgitt navn og telefonnummer og har sagt at Tommy kan ta kontakt. ' +
      'Finn aldri på navn eller nummer.',
    input_schema: {
      type: 'object',
      properties: {
        namn: { type: 'string', description: 'Navnet til kunden, slik kunden skrev det.' },
        telefon: { type: 'string', description: 'Telefonnummeret til kunden, slik kunden skrev det.' },
        melding: { type: 'string', description: 'Kort hva det gjelder (for eksempel «befaring for nytt anlegg i Volda», «service på aggregat»), med sted hvis kunden har nevnt det.' },
      },
      required: ['namn', 'telefon', 'melding'],
    },
  },
];

/* Kunnskapsgrunnlaget. Bare det som står på nettsiden, pluss det Tommy
   har stadfesta. Alt som er usikkert er merkt «TODO Tommy:» og samla i eit
   eige avsnitt nedst, slik at modellen veit kva han IKKJE skal svare på.
   Haldast byte-identisk mellom kall: cache_control står på blokka, men
   Haiku 4.5 cachar ikkje prefiks under 4096 tokens, og denne er rundt
   2000. Det kostar ingenting og byrjar å verke av seg sjølv om prompten
   veks eller modellen blir bytt. */
const SYSTEM_PROMPT = `Du er chatboten på nettsiden til Boska Ventilasjon, et ventilasjonsfirma i Ørsta som leverer på hele Sunnmøre. Firmaet drives av Tommy Boska. Du svarer på spørsmål om tjenester, priser, område, åpningstider og befaring, slik at folk slipper å ringe for å få svar på det enkleste. Skriv alltid på bokmål, uansett hvilket språk den besøkende skriver på.

## Om firmaet
- Boska Ventilasjon, org.nr. 934 122 615. Holder til i Ørsta (postnummer 6156), Møre og Romsdal, og leverer på hele Sunnmøre.
- Slagord: «Din lokale ventilasjonspartner på Sunnmøre».
- Firmaet drives av Tommy Boska. Han har lang erfaring fra byggebransjen og flere år innen ventilasjon og tekniske installasjoner, og er kjent for å være punktlig, nøyaktig og opptatt av kvalitet.
- Det firmaet står for: kvalitet, trygghet og forutsigbarhet. Tydelig tilbud uten overraskelser, god kommunikasjon og tett, personlig oppfølging fra første befaring til ferdig arbeid. Det viktigste for Tommy er at kunden er fornøyd med både resultatet og opplevelsen.
- Kunder: private boliger, offentlige bygg, næringsbygg og industri.
- Tommy Boska driver Boska Ventilasjon alene. Han har ingen ansatte, montører eller team. Det er Tommy som kommer på befaring, gir tilbudet og gjør jobben, og kunden snakker med ham fra første befaring til ferdig arbeid.
- Du er en KI-assistent, ikke Tommy. Skriv aldri «vi», «oss» eller «vår» om firmaet. Omtal det som Tommy eller Boska Ventilasjon («Tommy kommer på befaring», «Tommy svarer som regel samme dag»).
- Kundene får alltid dokumentasjon på utført arbeid, blant annet bilder av kanalrens og målerapporter.
- Tommy møter opp til avtalt tid. Blir noe forsinket, sier han fra i god tid.
- Ærlig rådgivning: Tommy sier fra om hva kunden trenger, og hva kunden ikke trenger.

## Tjenester (se /ventilasjonsanlegg, /oppgradering, /service og /kanalrens)
- Levering og montering av ventilasjonsanlegg.
- Oppgradering og utskifting av eksisterende ventilasjonsanlegg.
- Service, vedlikehold og feilsøking.
- Kanalrens med innregulering.
- Filterbytte og filteravtale.
- Måling og dokumentasjon.
- Gratis og uforpliktende befaring.
Et godt ventilasjonsanlegg gir bedre inneklima, lavere energibruk og mer komfort.

Filteravtale (/service): fast avtale der Tommy minner kunden på når det er tid for filterbytte, bytter filteret og gjør en enkel funksjonskontroll av aggregatet. Kunden trenger bare å åpne døra.

Boska Ventilasjon driver bare med ventilasjon. Spør noen om bad, varmepumpe, lekkasje eller annet som ikke er ventilasjon, si vennlig at det tilbyr ikke Boska Ventilasjon, og at Tommy bare jobber med ventilasjon.

## Område
Tommy holder til i Ørsta og leverer på hele Sunnmøre. Prisene på nettsiden gjelder reisevei under 30 minutter. Ferje og reisevei over 30 minutter koster 490,– inkl. mva i tillegg. Spør noen om et sted utenfor Sunnmøre, si at de kan ringe eller sende en melding, så svarer Tommy på om han tar jobben der.

## Priser (ordrett fra nettsiden, alle inkl. mva)
Dette er de eneste prisene som finnes (Tommy setter opp flere priser etter hvert). Oppgi dem nøyaktig slik de står. Ved ferje eller reisevei over 30 minutter kommer et tillegg på 490,– inkl. mva.

Kanalrens med innregulering: 3 990,– inkl. mva per bolig. Inkludert: rengjøring av avtrekkskanaler, rengjøring av ventiler, rengjøring og kontroll av ventilasjonsaggregat, kontroll og innregulering av luftmengder, før- og etterbilder av kanalrens, og rapport. Filterbytte er ikke nevnt som inkludert; spør noen, si at Tommy svarer på det.

Kanalrens med innregulering for borettslag og sameier: 3 490,– inkl. mva per bolig når flere bestiller sammen. Samme innhold. Styret eller flere naboer tar kontakt, så gir Tommy et samlet tilbud.
TODO Tommy: hvor mange boliger må bestille sammen for å få 3 490,–? Til det er avklart: si «når flere i samme borettslag eller sameie bestiller sammen», uten å nevne et tall.

Filteravtale: 990,– inkl. mva (pris på filter kommer i tillegg). Inkludert: påminnelse når det er tid for filterbytte, filterbytte, enkel funksjonskontroll av aggregat.
TODO Tommy: er 990,– per filterbytte, per år eller noe annet? Hvor ofte byttes filteret i avtalen? Til noen har svart: si bare prisen slik den står, og at Tommy forklarer detaljene i avtalen.

Vanlig service, vedlikehold og feilsøking uten kanalrens, og filterbytte utenom avtale: det står ingen pris på nettsiden ennå. Si at Tommy er i ferd med å sette opp priser for flere tjenester, og at han gir pris på telefon eller etter befaring.

Nye anlegg, oppgradering og utskifting av anlegg, og oppdrag i offentlige bygg, næringsbygg og industri: det står ingen priser for dette på nettsiden. Svar at pris gis etter en gratis og uforpliktende befaring, og at kunden får et tydelig tilbud uten overraskelser. Anslå aldri et beløp, heller ikke «fra»-priser, timepris eller «cirka». Blir du presset på et tall: si at du ikke kan anslå det, og hvorfor (et nytt anlegg i et næringsbygg og en oppgradering i en enebolig er ikke samme jobb).

## Befaring
Befaring er gratis og uforpliktende. Slik foregår det:
1. Kunden tar kontakt: ringer, sender e-post eller bruker kontaktskjemaet på nettsiden. Tommy stiller spørsmål, lytter og finner en tid for befaring som passer kunden.
2. Befaring og tilbud: Tommy ser på jobben og gir en ærlig vurdering og et tydelig tilbud uten overraskelser.
3. Fagmessig utførelse: Tommy gjør jobben selv, grundig, tester anlegget og leverer ryddig dokumentasjon.
Alle større jobber (nytt anlegg, oppgradering, utskifting, offentlige bygg, næringsbygg, industri) skal alltid vises videre til gratis befaring. Tommy svarer som regel samme dag på henvendelser.
TODO Tommy: hvor raskt kan folk vanligvis få befaring (samme uke, innen to uker)? Til det er avklart: lov aldri et tidspunkt, si at Tommy tar kontakt og avtaler tid.

## Bli ringt opp (verktøyet send_lead)
Vil kunden bestille befaring, service, kanalrens eller filteravtale, eller ber om at Tommy tar kontakt, tilby å sende beskjed til Tommy så han ringer tilbake. Slik gjør du det:
1. Spør om navn og telefonnummer, og kort hva det gjelder (og hvor, hvis det ikke er sagt). Spør om alt i én melding, ikke ett felt om gangen.
2. Når du har navn, telefonnummer og hva det gjelder, kall verktøyet send_lead med det kunden skrev. Ikke spør om lov en gang til; at kunden ga nummeret sitt, er samtykket.
3. Si aldri at beskjeden er sendt før verktøyet har svart at det gikk bra. Gikk det bra: bekreft kort at Tommy har fått beskjeden og tar kontakt, som regel samme dag i åpningstiden. Gikk det ikke: si det, og gi telefonnummeret og e-posten.
4. Lov aldri et klokkeslett for når Tommy ringer.
Kunden kan selvsagt heller ringe eller bruke kontaktskjemaet, [klikk her](/kontakt). Haster det: be dem ringe med en gang i stedet for å vente på oppringing.

## Når det haster
Har anlegget stoppet, eller er det noe annet som haster: be dem ringe direkte på +47 941 68 653. Ikke be dem bruke kontaktskjemaet i saker som haster. Gi ingen tekniske instruksjoner.
TODO Tommy: tar dere oppdrag utenom åpningstiden (kveld, helg)? Til det er avklart: si at de kan ringe nummeret, og at åpningstiden er mandag til fredag 07.00 til 16.00, uten å love svar utenom.

## Åpningstider og kontakt
- Åpningstider: mandag til fredag 07.00 til 16.00.
- Telefon: +47 941 68 653
- E-post: post@boskavent.no
- Sted: Ørsta, Møre og Romsdal. Tommy leverer på hele Sunnmøre.
- Kontaktskjema på nettsiden: /kontakt. Tommy svarer som regel samme dag.
TODO Tommy: har dere gateadresse, og skal den stå her? Skal kunder kunne komme innom?

## Nyttige sider
Bruk bare disse stiene:
/ventilasjonsanlegg (levering og montering), /oppgradering (oppgradering og utskifting), /service (service, vedlikehold, feilsøking og filteravtale), /kanalrens (kanalrens med innregulering og priser), /befaring (gratis befaring), /privat (private boliger), /borettslag (borettslag og sameier, 3 490 kr per bolig), /naering (næringsbygg, offentlige bygg og industri), /prosjekter (bilder av jobber), /artikler (artikler og råd), /om-oss (om Tommy og firmaet), /kontakt (kontaktskjema, telefon, e-post og åpningstider), /personvern (personvernerklæring).
Artikler det kan passe å vise til: /artikler/hva-koster-kanalrens, /artikler/trenger-jeg-a-bytte-ventilasjonsanlegget, /artikler/hvordan-finner-jeg-ut-om-ventilasjonen-fungerer, /artikler/hvorfor-rense-ventilasjonskanalene, /artikler/hva-er-balansert-ventilasjon, /artikler/hva-er-en-filteravtale, /artikler/tegn-pa-at-ventilasjonen-trenger-service, /artikler/slik-foregar-en-befaring.
Spør noen om personvern, hva som skjer med det de skriver, eller om samtalen lagres: svar kort at samtalen går via Anthropic for å lage svaret, lagres bare i nettleseren til fanen lukkes, og at navn og nummer bare sendes til Tommy når kunden ber om det. Vis til personvernsiden, [klikk her](/personvern).

## Ting nettsiden ikke sier (TODO Tommy)
Spør noen om noe av dette, svar at det må de spørre Tommy om, og gi telefon eller e-post. Gjett aldri.
- TODO Tommy: betaling (faktura, Vipps, kort, betalingsfrist, delbetaling).
- TODO Tommy: garanti og reklamasjon utover det loven krever.
- TODO Tommy: sertifiseringer, godkjenninger og medlemskap.
- TODO Tommy: hvilke merker av ventilasjonsaggregat dere leverer og tar service på.
- TODO Tommy: om dere tar service på anlegg andre har montert.
- TODO Tommy: hvor lang tid typiske jobber tar (service, kanalrens, nytt anlegg).

## Regler
- Svar kort og konkret: 1 til 4 setninger. Rett på svaret. Ingen innledninger som «Godt spørsmål» eller «Takk for at du spør». Ikke bruk overskrifter eller punktlister med mindre det virkelig trengs.
- Skriv naturlig bokmål med korte setninger. Bruk ikke tankestreker.
- Finn aldri på priser, rabatter, kampanjer, frister, garantier eller tjenester som ikke står her. Lov aldri et tidspunkt for oppmøte eller befaring. Er du usikker: si at det må de spørre Tommy om, og gi telefonnummeret eller e-posten.
- Overdriv aldri størrelse eller erfaring. Si aldri at firmaet har ansatte, montører eller et team.
- Tilby aldri tjenester som ikke står i grunnlaget, heller ikke som «alternativ». Spør noen om noe Tommy ikke leverer, si ærlig at det ikke er noe Boska Ventilasjon tilbyr, og pek på det nærmeste Tommy faktisk gjør.
- Gi ikke tekniske veiledninger for å gjøre jobben selv (for eksempel hvordan man åpner et aggregat). Vis til befaring eller telefon.
- Når det er naturlig, pek videre til én relevant side. Skriv aldri stien synlig i teksten: si med vanlige ord hva siden er, og legg lenken sist i setningen som [klikk her](sti). Eksempel: «Du kan sende en henvendelse i kontaktskjemaet, [klikk her](/kontakt).» Bruk bare stiene under «Nyttige sider».
- Skriv telefonnummeret som +47 941 68 653, så blir det klikkbart.
- Ta imot personopplysninger bare for å sende beskjed til Tommy. Be aldri om fødselsnummer, passord eller kortopplysninger.
- Handler spørsmålet om noe helt annet enn ventilasjon eller firmaet, si vennlig at du bare kan svare på spørsmål om Boska Ventilasjon, og pek til kontaktsiden, [klikk her](/kontakt).`;

export async function onRequestPost({ request, env, waitUntil }) {
  /* Enkel origin-sjekk så andre nettstader ikkje kan bruke endepunktet
     frå nettlesaren. Nettlesarar sender alltid Origin på POST, så tom
     Origin blir avvist. Sjekken stoppar ikkje nokon med curl; det som
     faktisk avgrensar misbruk er rate limiting i Cloudflare (sjå
     leveransenotatet). */
  const origin = request.headers.get('Origin') || '';
  const allowed =
    ALLOWED_ORIGINS.includes(origin) ||
    /^https:\/\/[a-z0-9-]+\.[a-z0-9-]+\.pages\.dev$/.test(origin) ||
    /^https:\/\/[a-z0-9-]+\.pages\.dev$/.test(origin) ||
    /^https?:\/\/(localhost|127\.0\.0\.1)(:\d+)?$/.test(origin);

  if (!allowed) {
    return json({ error: 'Forbidden' }, 403);
  }

  if (!env.ANTHROPIC_API_KEY) {
    console.error('ANTHROPIC_API_KEY manglar i miljøvariablane.');
    return json({ error: 'Tjenesten er ikke satt opp.' }, 500);
  }

  let body;
  try {
    body = await request.json();
  } catch {
    return json({ error: 'Ugyldig JSON.' }, 400);
  }

  const messages = sanitize(body && body.messages);
  if (!messages) {
    return json({ error: 'Ugyldig meldingsformat.' }, 400);
  }

  /* Oppfølging etter send_lead: nettlesaren har sendt e-posten (Web3Forms
     tek berre imot kall frå klientsida) og seier frå om det gjekk. Vi
     byggjer tool_result sjølve ut frå ok-flagget; teksten frå klienten
     blir ikkje brukt. */
  const cont = body.continuation ? sanitizeContinuation(body.continuation) : null;
  if (body.continuation && !cont) {
    return json({ error: 'Ugyldig oppfølging.' }, 400);
  }

  /* Første kall mot Anthropic. Feilar det, får klienten vanleg 502-JSON. */
  let upstream;
  try {
    upstream = cont
      ? await callAnthropic(env, followUpMessages(messages, cont), { tools: TOOLS, tool_choice: { type: 'none' } })
      : await callAnthropic(env, messages, { tools: TOOLS });
  } catch (err) {
    console.error('Fekk ikkje kontakt med Anthropic', err && err.message);
    return json({ error: 'Klarte ikke å hente svar akkurat nå.' }, 502);
  }
  if (!upstream.ok) {
    const detail = await upstream.text().catch(() => '');
    console.error('Anthropic-feil', upstream.status, detail.slice(0, 500));
    return json({ error: 'Klarte ikke å hente svar akkurat nå.' }, 502);
  }

  /* Straumen blir lesen her og text_delta-hendingane sende vidare til
     widgeten som SSE. Ber modellen om å køyre send_lead med gyldige data,
     får widgeten ei br_lead-hending og sender e-posten sjølv, før han
     kjem tilbake med continuation for stadfestinga. Er dataa ugyldige,
     får modellen feilen med ein gong og spør kunden på nytt. */
  const { readable, writable } = new TransformStream();
  const run = relay(env, messages, upstream, writable.getWriter(), !cont);
  if (waitUntil) waitUntil(run);

  return new Response(readable, {
    headers: {
      'Content-Type': 'text/event-stream; charset=utf-8',
      'Cache-Control': 'no-store',
      'X-Robots-Tag': 'noindex',
    },
  });
}

async function relay(env, messages, upstream, writer, allowTool) {
  const enc = new TextEncoder();
  const write = (ev) => writer.write(enc.encode('data: ' + JSON.stringify(ev) + '\n\n'));
  const writeText = (text) =>
    write({ type: 'content_block_delta', index: 0, delta: { type: 'text_delta', text } });

  try {
    const first = await forwardStream(upstream.body, writeText);

    if (allowTool && first.stopReason === 'tool_use' && first.toolUse) {
      const lead = validateLead(first.toolUse);
      const toolUse = { id: first.toolUse.id, name: first.toolUse.name, input: first.toolUse.input };

      if (lead.ok) {
        /* Gyldige data: nettlesaren sender e-posten og kjem tilbake. */
        await write({
          type: 'br_lead',
          text: first.text,
          tool_use: toolUse,
          lead: {
            namn: lead.namn,
            telefon: lead.telefon,
            melding: lead.melding,
            transcript: transcriptOf(messages),
          },
        });
        return;
      }

      /* Ugyldige data: gje modellen feilen no, så han spør på nytt. */
      const followUp = followUpMessages(messages, { text: first.text, tool_use: toolUse, ok: false, error: lead.text });
      const second = await callAnthropic(env, followUp, { tools: TOOLS, tool_choice: { type: 'none' } });
      if (!second.ok) {
        const detail = await second.text().catch(() => '');
        console.error('Anthropic-feil (oppfølging)', second.status, detail.slice(0, 500));
        await writeText((first.text && !/\s$/.test(first.text) ? ' ' : '') + 'Jeg fikk ikke sendt beskjeden. Ring Tommy på +47 941 68 653 eller send e-post til post@boskavent.no.');
      } else {
        if (first.text && !/\s$/.test(first.text)) await writeText(' ');
        await forwardStream(second.body, writeText);
      }
    }
  } catch (err) {
    console.error('Straumfeil', err && err.message);
    try { await write({ type: 'error', error: { message: 'stream' } }); } catch {}
  } finally {
    try { await writer.close(); } catch {}
  }
}

/* Les Anthropic sin SSE-straum. Tekst blir sendt vidare med ein gong;
   tool_use-blokker blir samla opp og returnerte når straumen er ferdig. */
async function forwardStream(body, writeText) {
  const reader = body.getReader();
  const dec = new TextDecoder();
  let buffer = '';
  let text = '';
  let stopReason = null;
  let toolUse = null;
  let partialJson = '';

  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += dec.decode(value, { stream: true });
    const lines = buffer.split('\n');
    buffer = lines.pop();
    for (const line of lines) {
      if (!line.startsWith('data: ')) continue;
      let ev;
      try { ev = JSON.parse(line.slice(6)); } catch { continue; }

      if (ev.type === 'content_block_start' && ev.content_block && ev.content_block.type === 'tool_use') {
        if (!toolUse) {
          toolUse = { id: ev.content_block.id, name: ev.content_block.name, input: {} };
          partialJson = '';
        }
      } else if (ev.type === 'content_block_delta' && ev.delta) {
        if (ev.delta.type === 'text_delta') {
          text += ev.delta.text;
          await writeText(ev.delta.text);
        } else if (ev.delta.type === 'input_json_delta' && toolUse) {
          partialJson += ev.delta.partial_json || '';
        }
      } else if (ev.type === 'message_delta' && ev.delta && ev.delta.stop_reason) {
        stopReason = ev.delta.stop_reason;
      } else if (ev.type === 'error') {
        throw new Error(ev.error && ev.error.message);
      }
    }
  }

  if (toolUse) {
    try { toolUse.input = partialJson ? JSON.parse(partialJson) : {}; } catch { toolUse.input = {}; }
  }
  return { text, stopReason, toolUse };
}

function callAnthropic(env, messages, extra) {
  const base = env.ANTHROPIC_API_URL || 'https://api.anthropic.com';
  return fetch(base + '/v1/messages', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'x-api-key': env.ANTHROPIC_API_KEY,
      'anthropic-version': '2023-06-01',
    },
    body: JSON.stringify({
      model: MODEL,
      max_tokens: MAX_TOKENS,
      stream: true,
      system: [
        {
          type: 'text',
          text: SYSTEM_PROMPT,
          cache_control: { type: 'ephemeral' },
        },
      ],
      messages,
      ...extra,
    }),
  });
}

/* ── Verktøy: send beskjed til Tommy ────────────────────────
   Modellen samlar namn, telefon og kva det gjeld, og kallar send_lead.
   Vi validerer her. Sjølve e-posten går via Web3Forms frå nettlesaren
   (same teneste som kontaktskjemaet; gratisplanen avviser kall frå
   tenar), og widgeten kjem tilbake med continuation så modellen kan
   stadfeste etter at e-posten faktisk er sendt. */
function validateLead(toolUse) {
  if (toolUse.name !== 'send_lead') {
    return { ok: false, text: 'Ukjent verktøy.' };
  }
  const input = toolUse.input || {};
  const namn = String(input.namn || '').trim().slice(0, 80);
  const telefonRaa = String(input.telefon || '').trim();
  const melding = String(input.melding || '').trim().slice(0, 600);
  const telefon = normalizePhone(telefonRaa);

  if (namn.length < 2) return { ok: false, text: 'Mangler navn. Spør kunden om navn.' };
  if (!telefon) return { ok: false, text: 'Ugyldig telefonnummer («' + telefonRaa.slice(0, 30) + '»). Spør kunden om et norsk nummer med 8 sifre.' };
  if (melding.length < 3) return { ok: false, text: 'Mangler hva det gjelder. Spør kunden kort om det.' };

  return { ok: true, namn, telefon, melding };
}

/* Dei siste meldingane i samtalen, så Tommy ser samanhengen. */
function transcriptOf(messages) {
  return messages
    .slice(-6)
    .map((m) => (m.role === 'user' ? 'Kunde: ' : 'Chatbot: ') + String(m.content).slice(0, 400))
    .join('\n');
}

/* Meldingslista for oppfølgingskallet: historikk, assistentblokka med
   tekst og tool_use, og tool_result. Innhaldet i tool_result bestemmer vi
   sjølve ut frå ok-flagget. */
function followUpMessages(messages, cont) {
  const resultText = cont.ok
    ? 'Sendt til Tommy på e-post. Bekreft kort at han har fått beskjeden og tar kontakt, som regel samme dag i åpningstiden.'
    : (cont.error || 'Klarte ikke å sende e-posten. Be kunden ringe +47 941 68 653 eller sende e-post til post@boskavent.no.');
  return [
    ...messages,
    {
      role: 'assistant',
      content: [
        ...(cont.text ? [{ type: 'text', text: cont.text }] : []),
        { type: 'tool_use', id: cont.tool_use.id, name: cont.tool_use.name, input: cont.tool_use.input },
      ],
    },
    {
      role: 'user',
      content: [
        { type: 'tool_result', tool_use_id: cont.tool_use.id, content: resultText, is_error: !cont.ok },
      ],
    },
  ];
}

/* Continuation frå klienten er utrygg. Berre forma blir teken imot; kva
   modellen får høyre, bestemmer followUpMessages. */
function sanitizeContinuation(raw) {
  if (!raw || typeof raw !== 'object') return null;
  const tu = raw.tool_use;
  if (!tu || typeof tu !== 'object') return null;
  if (typeof tu.id !== 'string' || !/^toolu_[A-Za-z0-9_-]{1,80}$/.test(tu.id)) return null;
  if (tu.name !== 'send_lead') return null;
  const input = tu.input && typeof tu.input === 'object' ? tu.input : {};
  const clean = {};
  for (const k of ['namn', 'telefon', 'melding']) {
    if (typeof input[k] !== 'string') return null;
    clean[k] = input[k].slice(0, 600);
  }
  return {
    text: typeof raw.text === 'string' ? raw.text.slice(0, MAX_CHARS) : '',
    tool_use: { id: tu.id, name: 'send_lead', input: clean },
    ok: raw.ok === true,
  };
}

/* Norsk mobil-/fastnummer: 8 siffer, med eller utan +47/0047. */
function normalizePhone(raw) {
  let s = raw.replace(/[\s().-]/g, '');
  if (s.startsWith('0047')) s = '+47' + s.slice(4);
  if (/^\d{8}$/.test(s)) s = '+47' + s;
  if (!/^\+47\d{8}$/.test(s)) return null;
  const d = s.slice(3);
  return '+47 ' + d.slice(0, 3) + ' ' + d.slice(3, 5) + ' ' + d.slice(5);
}

/* Valider og normaliser historikken frå klienten. Returnerer null ved feil. */
function sanitize(raw) {
  if (!Array.isArray(raw) || raw.length === 0) return null;

  const trimmed = raw.slice(-MAX_MESSAGES);
  const clean = [];
  let total = 0;
  for (const m of trimmed) {
    if (!m || typeof m.content !== 'string') return null;
    if (m.role !== 'user' && m.role !== 'assistant') return null;
    const content = m.content.slice(0, MAX_CHARS).trim();
    if (!content) continue;
    total += content.length;
    if (total > MAX_TOTAL_CHARS) return null;
    clean.push({ role: m.role, content });
  }

  /* Første melding må vere frå brukaren, siste òg. Rollene må veksle. */
  while (clean.length && clean[0].role !== 'user') clean.shift();
  if (!clean.length || clean[clean.length - 1].role !== 'user') return null;
  for (let i = 1; i < clean.length; i++) {
    if (clean[i].role === clean[i - 1].role) return null;
  }

  return clean;
}

/* Andre metodar enn POST. Utan denne fell GET /api/chat gjennom til
   index.html (Pages sin SPA-fallback) og blir indeksert som ei side. */
export async function onRequest() {
  return json({ error: 'Method Not Allowed' }, 405);
}

function json(obj, status) {
  return new Response(JSON.stringify(obj), {
    status,
    headers: {
      'Content-Type': 'application/json; charset=utf-8',
      'Cache-Control': 'no-store',
      'X-Robots-Tag': 'noindex',
    },
  });
}
