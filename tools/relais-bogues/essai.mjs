// node tools/relais-bogues/essai.mjs : le relais, avec un faux GitHub et de faux limiteurs.
import assert from 'node:assert/strict';
import relay, { issue } from './relais.mjs';

const REPORT = "== Description ==\nLe troll vole @quelqu'un ![x](http://a)\n\n== Jeu ==\nversion : 0.1.0\n";
let sent = [];
let github = 201;
globalThis.fetch = async (url, options) => {
  sent.push({ url, options });
  return new Response('{}', { status: github });
};
const env = (left = 9) => ({
  DEPOT: 'moi/prive', CLE_GITHUB: 'secret',
  PAR_JOUEUR: { limit: async () => ({ success: left-- > 0 }) }, TOTAL: { limit: async () => ({ success: true }) },
});
const post = (body, e = env()) => relay.fetch(new Request('https://r/', { method: 'POST', body }), e);

assert.equal((await post(REPORT)).status, 201);
assert.equal(sent[0].url, 'https://api.github.com/repos/moi/prive/issues');
const made = JSON.parse(sent[0].options.body);
assert.ok(made.title.startsWith('Bogue : Le troll vole') && !/[@[\]]/.test(made.title), made.title);
assert.ok(made.body.startsWith('```text\n') && made.body.includes('version : 0.1.0'));

sent = [];
assert.equal((await relay.fetch(new Request('https://r/'), env())).status, 405);
assert.equal((await post('publicité')).status, 400);
assert.equal((await post(REPORT + 'x'.repeat(70000))).status, 413);
assert.equal((await post(REPORT, env(0))).status, 429);
assert.equal(sent.length, 0, 'rien ne part vers GitHub');
github = 401;
assert.equal((await post(REPORT)).status, 502);

// On ne sort pas du bloc de texte, et la fiche tient chez GitHub.
const sly = issue('== Description ==\n````\n@tous\n````');
assert.ok(sly.body.startsWith('`````text\n') && sly.body.endsWith('\n`````'));
assert.ok(issue(`== Description ==\n${'`'.repeat(60000)}`).body.length < 65536);
assert.equal(issue('== Description ==\n\n\n== Jeu ==\n').title, 'Bogue : sans description');
console.log('RÉSUMÉ relais : 0 échec(s)');
