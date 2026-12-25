// Relais des rapports de bogue : le jeu lui envoie un texte, il en fait une fiche (« issue »)
// dans un dépôt GitHub PRIVÉ. Il garde la clé GitHub hors du jeu. Mode d'emploi : docs/bogues.md.
//
// Réglages (Cloudflare) : DEPOT « compte/nom », secret CLE_GITHUB, limiteurs PAR_JOUEUR et TOTAL.

const MAX_BYTES = 65536; // comme src/report/bug_sender.gd
const MAX_BODY = 60000; // GitHub refuse au-delà de 65 536 signes
const TITLE_MAX = 80;
const START = '== Description =='; // début de tout rapport (bug_report.gd)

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

/** La fiche : le rapport reste du texte brut, sans mention, lien ni image actifs. */
export function issue(text) {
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
    if (!(await env.PAR_JOUEUR.limit({ key: player })).success) return answer(429);
    if (!(await env.TOTAL.limit({ key: 'tous' })).success) return answer(429);
    const text = await readText(request);
    if (text === null) return answer(413);
    if (!text.startsWith(START)) return answer(400);
    const made = await fetch(`https://api.github.com/repos/${env.DEPOT}/issues`, {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${env.CLE_GITHUB}`,
        Accept: 'application/vnd.github+json',
        'Content-Type': 'application/json',
        'User-Agent': 'relais-bogues',
      },
      body: JSON.stringify(issue(text)),
    });
    return answer(made.status === 201 ? 201 : 502);
  },
};
