import { pathToFileURL } from 'node:url';

const SITE = 'https://kyro.rip';
const CATALOG_URL = 'https://raw.githubusercontent.com/fuckcatto/kyro/main/catalog.json';
const INITIAL_CATALOG = [
  {
    "slug": "itch-io",
    "name": "itch.io",
    "category": "gaming"
  },
  {
    "slug": "libreoffice",
    "name": "LibreOffice",
    "category": "software"
  },
  {
    "slug": "project-gutenberg",
    "name": "Project Gutenberg",
    "category": "discovery"
  },
  {
    "slug": "eff",
    "name": "Electronic Frontier Foundation",
    "category": "privacy"
  },
  {
    "slug": "pbs",
    "name": "PBS",
    "category": "entertainment"
  }
];

const stringOption = (name, description, required = false) => ({ type: 3, name, description, required, max_length: 80 });
export const COMMANDS = Object.freeze([
  { name: 'kyro', description: 'Open Kyro.', type: 1 },
  { name: 'collection', description: 'Browse the Kyro collection.', type: 1 },
  { name: 'community', description: 'Join the Kyro Discord community.', type: 1 },
  { name: 'search', description: 'Find a resource by name or category.', type: 1, options: [stringOption('query', 'Name or category', true)] },
  { name: 'random', description: 'Discover a random curated resource.', type: 1, options: [stringOption('category', 'Optional category')] },
  { name: 'categories', description: 'See available resource categories.', type: 1 },
  { name: 'help', description: 'See what Kyro can do.', type: 1 },
  { name: 'ping', description: 'Check whether Kyro is online.', type: 1 },
]);

export const RESPONSES = Object.freeze({
  kyro: SITE + '/',
  collection: SITE + '/collection/',
  community: 'https://discord.gg/sXUpCHF6zW',
});

const normalize = value => String(value ?? '').trim().toLowerCase();
const cleanLabel = value => String(value).replace(/[\[\]<>*_`~|@]/g, '').replace(/[\r\n\x00-\x1f]/g, ' ').trim().slice(0, 100);
export function validateCatalog(value) {
  if (!Array.isArray(value) || value.length > 10000) throw new Error('Invalid catalog');
  const seen = new Set();
  return value.map(entry => {
    if (!entry || typeof entry.slug !== 'string' || !/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(entry.slug) || entry.slug.length > 100 ||
        typeof entry.name !== 'string' || !entry.name.trim() || typeof entry.category !== 'string' || !entry.category.trim() ||
        seen.has(entry.slug)) throw new Error('Invalid resource');
    const name = cleanLabel(entry.name), category = cleanLabel(entry.category).toLowerCase();
    if (!name || !category) throw new Error('Invalid resource labels');
    seen.add(entry.slug);
    return { slug: entry.slug, name, category };
  });
}

export function createCatalog({ fetcher = globalThis.fetch, clock = Date.now, ttl = 300000, seed = INITIAL_CATALOG } = {}) {
  let entries = validateCatalog(seed), lastFetch = -Infinity, pending;
  function refresh() {
    if (pending) return pending;
    if (clock() - lastFetch < ttl) return Promise.resolve(entries);
    lastFetch = clock();
    pending = Promise.resolve().then(async () => {
      try {
        const response = await fetcher(CATALOG_URL, { signal: AbortSignal.timeout(3000), redirect: 'error' });
        if (!response.ok) throw new Error('Catalog unavailable');
        entries = validateCatalog(await response.json());
      } catch {
        // Keep last validated snapshot, not a partial or malformed catalog.
      } finally { pending = undefined; }
      return entries;
    });
    return pending;
  }
  return { get: () => entries, refresh };
}

export function searchCatalog(entries, query) {
  const q = normalize(query);
  if (!q) return [];
  const tokens = q.split(/\s+/);
  return entries.filter(entry => {
    const haystack = normalize(entry.name + ' ' + entry.slug + ' ' + entry.category);
    return tokens.every(token => haystack.includes(token));
  }).sort((a,b) => (normalize(b.name) === q) - (normalize(a.name) === q) ||
    Number(normalize(b.name).startsWith(q)) - Number(normalize(a.name).startsWith(q)) || a.name.localeCompare(b.name)).slice(0,5);
}
const link = entry => '**' + entry.name + '** · ' + entry.category + '\n<' + SITE + '/' + entry.slug + '/>';
export function respond(name, options = {}, entries = [], latency = -1, rng = Math.random) {
  if (Object.hasOwn(RESPONSES, name)) return RESPONSES[name];
  switch (name) {
    case 'search': {
      const matches = searchCatalog(entries, options.query);
      return matches.length ? matches.map(link).join('\n\n') : 'No matching resources. Try another name or /categories.';
    }
    case 'random': {
      const category = normalize(options.category);
      const pool = category ? entries.filter(entry => entry.category === category) : entries;
      return pool.length ? link(pool[Math.min(pool.length - 1, Math.floor(rng() * pool.length))]) : 'No resources in that category. Try /categories.';
    }
    case 'categories': {
      const counts = new Map();
      for (const entry of entries) counts.set(entry.category, (counts.get(entry.category) || 0) + 1);
      if (!counts.size) return 'The collection is empty.';
      return '**Kyro collection**\n' + [...counts].sort(([a],[b]) => a.localeCompare(b)).slice(0,15).map(([category,count]) => category + ' · ' + count).join('\n') + '\n\nTotal: ' + entries.length;
    }
    case 'help': return '**kyro.**\n' + COMMANDS.filter(c=>c.name !== 'help').map(c => '\x60/' + c.name + '\x60 — ' + c.description).join('\n');
    case 'ping': return 'Kyro is online.' + (Number.isFinite(latency) && latency >= 0 ? ' Gateway: ' + Math.round(latency) + ' ms.' : '');
    default: return null;
  }
}

export function installKyro(client, readyEvent = 'clientReady', catalog = createCatalog()) {
  if (!client || typeof client.on !== 'function') throw new TypeError('Discord client required');
  client.once(readyEvent, async () => {
    void catalog.refresh();
    try {
      await client.application.commands.set(COMMANDS.map(command => ({ ...command })));
      client.user.setPresence({ status: 'online', activities: [{ name: 'kyro.rip', type: 0 }] });
      console.log('[kyro] Ready; global commands replaced.');
    } catch { console.error('[kyro] Could not finish startup; review Discord application configuration.'); }
  });
  client.on('interactionCreate', async interaction => {
    if (!interaction.isChatInputCommand() || !COMMANDS.some(c => c.name === interaction.commandName)) return;
    void catalog.refresh();
    try {
      const options = { query: interaction.options?.getString('query'), category: interaction.options?.getString('category') };
      const content = respond(interaction.commandName, options, catalog.get(), client.ws?.ping);
      if (content !== null) await interaction.reply({ content, allowedMentions: { parse: [] }, flags: 64 });
    } catch { console.error('[kyro] Command reply failed.'); }
  });
}

async function main() {
  const token = process.env.DISCORD_TOKEN;
  if (!token) throw new Error('Configure DISCORD_TOKEN in the hosting panel.');
  const { Client, GatewayIntentBits, Events } = await import('discord.js');
  const client = new Client({ intents: [GatewayIntentBits.Guilds] });
  installKyro(client, Events.ClientReady);
  await client.login(token);
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  main().catch(() => {
    console.error('[kyro] Startup failed. Check dependency, token and Discord configuration privately.');
    process.exitCode = 1;
  });
}
