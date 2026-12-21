// Regressione: il contenuto che arriva da WhatsApp non deve poter iniettare
// markup nella pagina. Testo del messaggio, nome del mittente, nome del
// contatto: chi scrive controlla tutti e tre, e finiscono in innerHTML.
//
//   node ui/test/escaping.test.js            (usa ui/views/index.ejs)
//   node ui/test/escaping.test.js <file>     (per confrontare due versioni)
//
// Le funzioni vengono ESTRATTE dal file vero, non ricopiate: se index.ejs
// cambia, cambia anche cio' che viene messo alla prova.
// Estrae le funzioni VERE da index.ejs e le esegue sui payload.
// Oracolo: si guardano i TAG REALMENTE prodotti, non le stringhe. Un
// "onerror=" dentro testo escapato e' testo, non un gestore di eventi.
const fs = require('fs');
const src = fs.readFileSync(process.argv[2] || require('path').join(__dirname, '..', 'views', 'index.ejs'), 'utf8');

function estrai(nome) {
  const i = src.indexOf(`function ${nome}(`);
  if (i < 0) throw new Error(`funzione ${nome} non trovata`);
  let d = 0;
  for (let k = src.indexOf('{', i); k < src.length; k++) {
    if (src[k] === '{') d++;
    else if (src[k] === '}') { d--; if (d === 0) return src.slice(i, k + 1); }
  }
  throw new Error(`graffe non bilanciate in ${nome}`);
}

const contactsCache = { '00000000000': '<img src=x onerror=alert(1)>' };
const codice = ['testoSicuro', 'replaceMentions', 'parseStructuredMessage', 'linkify']
  .map(estrai).join('\n\n');
const linkify = new Function('contactsCache', codice + '\nreturn linkify;')(contactsCache);

// tag che il nostro codice genera di proposito
const TAG_LECITI = new Set(['div', 'span', 'a', 'br', '/div', '/span', '/a']);

function analizza(html) {
  const problemi = [];
  for (const m of html.matchAll(/<\s*(\/?[a-zA-Z][a-zA-Z0-9]*)([^>]*)>/g)) {
    const tag = m[1].toLowerCase(), attr = m[2] || '';
    if (!TAG_LECITI.has(tag)) problemi.push(`tag non previsto <${tag}>`);
    if (/\son[a-z]+\s*=/i.test(attr)) problemi.push(`gestore di eventi su <${tag}>`);
    if (/(href|src)\s*=\s*["']?\s*javascript:/i.test(attr)) problemi.push(`javascript: in <${tag}>`);
  }
  return problemi;
}

const payload = [
  ['script tag',          '<script>alert(1)</script>'],
  ['img onerror',         '<img src=x onerror=alert(1)>'],
  ['rottura attributo',   '" onmouseover="alert(1)'],
  ['href javascript:',    '<a href="javascript:alert(1)">clicca</a>'],
  ['svg onload',          '<svg/onload=alert(1)>'],
  ['payload in bullet',   '• <img src=x onerror=alert(1)>'],
  ['payload in titolo',   '**<script>alert(1)</script>**'],
  ['payload in lista',    '1. <iframe src=javascript:alert(1)>'],
  ['menzione avvelenata', 'ciao @00000000000 come va'],
  ['url javascript',      'javascript:alert(1)'],
  ['chiusura anticipata', '</a><img src=x onerror=alert(1)>'],
];
const legittimo = [
  ['link semplice',  'guarda https://example.com/pagina', o => /<a href="https:\/\/example\.com\/pagina"/.test(o)],
  ['link con &',     'https://example.com/?a=1&b=2',      o => /<a href="https:\/\/example\.com\/\?a=1&amp;b=2"/.test(o)],
  ['elenco puntato', '• primo\n• secondo',                o => (o.match(/<div style="display: flex/g) || []).length === 2],
  ['minore di',      'se 3 < 5 allora ok',                o => o.includes('3 &lt; 5') && !/<\s*5/.test(o)],
  ['apostrofo',      "l'auto e' pronta",                  o => o.includes('&#39;')],
  ['menzione nota',  'ciao @00000000000',                 o => o.includes('@&lt;img') || o.includes('@<img') === false],
];

let ko = 0;
console.log('--- payload (nessun tag/gestore deve sopravvivere):');
for (const [nome, p] of payload) {
  const pr = analizza(linkify(p));
  if (pr.length) { ko++; console.log(`  FALLITO  ${nome}: ${pr.join(', ')}`); }
  else console.log(`  inerte   ${nome}`);
}
console.log('--- casi legittimi (devono continuare a funzionare):');
for (const [nome, p, ok] of legittimo) {
  const out = linkify(p);
  if (!ok(out)) { ko++; console.log(`  ROTTO    ${nome}\n      -> ${out.replace(/\s+/g,' ').slice(0,150)}`); }
  else console.log(`  ok       ${nome}`);
}
console.log(ko === 0 ? '\nTUTTO OK' : `\n${ko} PROBLEMI`);
process.exit(ko === 0 ? 0 : 1);
