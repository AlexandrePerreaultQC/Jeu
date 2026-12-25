// Relais des rapports de bogue : le jeu lui envoie un texte, il en fait une fiche (« issue »)
// dans un dépôt GitHub PRIVÉ. Il garde la clé GitHub hors du jeu. Mode d'emploi : docs/bogues.md.
//
// Réglages (Cloudflare, « Variables and Secrets ») : DEPOT « compte/nom » et le secret CLE_GITHUB.

const MAX_BYTES = 65536; // comme src/report/bug_sender.gd
const MAX_BODY = 60000; // GitHub refuse au-delà de 65 536 signes
const TITLE_MAX = 80;
const START = '== Description =='; // début de tout rapport (bug_report.gd)

// Limites : par joueur en mémoire (approximatif), et pour tous d'après les fiches déjà créées.
const PER_PLAYER = 3;
const PLAYER_MS = 60_000;
const IN_ALL = 30;
const ALL_MS = 3_600_000;
const PLAYERS_MAX = 5000;
const seen = new Map(); // adresse -> heures des derniers envois ; s'efface tout seul

const answer = (status) => new Response(null, { status });

/** Lit au plus MAX_BYTES, sans se fier à la taille annoncée. null : trop gros. */
async function readText(request) {
  if (!request.body) return '';
  const reader = request.body.getReader();
  const parts = [];
  let size = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    size += value.length;
    if (size > MAX_BYTES) {
      await reader.cancel();
      return null;
    }
    parts.push(value);
  }
  return new Blob(parts).text();
}

function tooOften(player, now) {
  const recent = (seen.get(player) ?? []).filter((at) => now - at < PLAYER_MS);
  if (recent.length >= PER_PLAYER) return true;
  if (seen.size >= PLAYERS_MAX) seen.clear();
  seen.set(player, [...recent, now]);
  return false;
}

function github(env, query, options = {}) {
  return fetch(`https://api.github.com/repos/${env.DEPOT}/issues${query}`, {
    ...options,
    headers: {
      Authorization: `Bearer ${env.CLE_GITHUB}`,
      Accept: 'application/vnd.github+json',
      'Content-Type': 'application/json',
      'User-Agent': 'relais-bogues',
    },
  });
}

/** La fiche : le rapport reste du texte brut, sans mention, lien ni image actifs. */
function issue(text) {
  const clean = text.replace(/\r/g, '').replace(/[\u0000-\u0008\u000b-\u001f\u007f]/g, '');
  const first = clean.slice(START.length).split('\n').map((l) => l.trim()).find((l) => l !== '') ?? '';
  const words = first.startsWith('== ') ? '' : first.replace(/[^\p{L}\p{N} .,:;!?'’()%+-]/gu, ' ').trim();
  // La clôture est plus longue que toute suite de ` du rapport : on ne peut pas en sortir.
  const longest = Math.max(2, ...(clean.match(/`+/g) ?? []).map((run) => run.length));
  const fence = '`'.repeat(Math.min(longest, 1000) + 1);
  const body = longest > 1000 ? clean.replaceAll('`', "'") : clean;
  return {
    title: `Bogue : ${words.slice(0, TITLE_MAX) || 'sans description'}`,
    body: `${fence}text\n${body.slice(0, MAX_BODY)}\n${fence}`,
  };
}

export default {
  async fetch(request, env) {
    if (request.method !== 'POST') return answer(405);
    const player = request.headers.get('CF-Connecting-IP') ?? 'inconnu'; // sert à compter, n'est jamais gardé
    if (tooOften(player, Date.now())) return answer(429);
    const text = await readText(request);
    if (text === null) return answer(413);
    if (!text.startsWith(START)) return answer(400);
    const latest = await github(env, `?state=all&sort=created&direction=desc&per_page=${IN_ALL}`);
    if (latest.status !== 200) return answer(502);
    const last = (await latest.json())[IN_ALL - 1];
    if (last && Date.now() - Date.parse(last.created_at) < ALL_MS) return answer(429);
    const made = await github(env, '', { method: 'POST', body: JSON.stringify(issue(text)) });
    return answer(made.status === 201 ? 201 : 502);
  },
};
