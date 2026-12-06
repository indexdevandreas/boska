/* Alt som kommer inn på de gamle adressene (boskaror.no og boskavent.no uten www)
   sendes videre til https://www.boskavent.no med samme sti, permanent (301). */
const GAMLE = new Set(['boskaror.no', 'www.boskaror.no', 'boskavent.no']);

export async function onRequest({ request, next }) {
  const url = new URL(request.url);
  if (GAMLE.has(url.hostname)) {
    return Response.redirect('https://www.boskavent.no' + url.pathname + url.search, 301);
  }
  return next();
}
