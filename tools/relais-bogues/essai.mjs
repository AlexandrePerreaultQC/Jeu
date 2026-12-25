// node tools/relais-bogues/essai.mjs : le relais, avec un faux GitHub.
import assert from 'node:assert/strict';
import relay from './relais.mjs';

const REPORT = "== Description ==\nLe troll vole @quelqu'un ![x](http://a)\n\n== Jeu ==\nversion : 0.1.0\n";
const env = { DEPOT: 'moi/prive', CLE_GITHUB: 'secret' };
let made = []; // fiches demandées
let made_status = 201;
let list = []; // fiches déjà là, la plus récente d'abord
globalThis.fetch = async (url, options) => {
  assert.ok(url.startsWith('https://api.github.com/repos/moi/prive/issues'));
  assert.equal(options.headers.Authorization, 'Bearer secret');
  if (options.method !== 'POST') return Response.json(list);
  made.push(JSON.parse(options.body));
  return new Response('{}', { status: made_status });
};
let players = 0;
const post = async (body, player = `joueur ${players++}`) =>
  (await relay.fetch(new Request('https://r/', { method: 'POST', body, headers: { 'CF-Connecting-IP': player } }), env)).status;
const card = async (text) => {
  assert.equal(await post(text), 201);
  return made.at(-1);
};

const first = await card(REPORT);
assert.ok(first.title.startsWith('Bogue : Le troll vole') && !/[@[\]]/.test(first.title), first.title);
assert.ok(first.body.startsWith('```text\n') && first.body.includes('version : 0.1.0'));

// Ce qui est refusé ne crée pas de fiche.
made = [];
assert.equal((await relay.fetch(new Request('https://r/'), env)).status, 405);
assert.equal(await post('publicité'), 400);
assert.equal(await post(REPORT + 'x'.repeat(70000)), 413);
const now = new Date().toISOString();
list = Array(30).fill({ created_at: now });
assert.equal(await post(REPORT), 429, 'trop de fiches en une heure');
list = [...Array(29).fill({ created_at: now }), { created_at: '2020-01-01T00:00:00Z' }];
assert.equal(made.length, 0);
for (const wanted of [201, 201, 201, 429]) assert.equal(await post(REPORT, 'le même'), wanted);
made_status = 401;
assert.equal(await post(REPORT), 502);
made_status = 201;

// On ne sort pas du bloc de texte, et la fiche tient chez GitHub.
const sly = await card('== Description ==\n````\n@tous\n````');
assert.ok(sly.body.startsWith('`````text\n') && sly.body.endsWith('\n`````'));
assert.ok((await card(`== Description ==\n${'`'.repeat(60000)}`)).body.length < 65536);
assert.equal((await card('== Description ==\n\n\n== Jeu ==\n')).title, 'Bogue : sans description');
console.log('RÉSUMÉ relais : 0 échec(s)');
