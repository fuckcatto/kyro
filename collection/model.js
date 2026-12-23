/* Pure collection model; shared by the page and offline regression tests. */
(function (root) {
  'use strict';
  const slugPattern = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;
  const reserved = new Set(['collection', 'scripts', 'assets', 'support', '404', 'tests', 'configs']);
  const validSlug = value => typeof value === 'string' && value.length <= 100 && slugPattern.test(value) && !reserved.has(value);
  const normalize = value => String(value ?? '').normalize('NFKD').replace(/\p{M}/gu, '').trim().toLowerCase();
  const clean = (value, limit) => typeof value === 'string' ? value.trim().slice(0, limit) : '';
  function validateCatalog(data) {
    if (!Array.isArray(data)) throw new TypeError('Invalid catalog');
    const seen = new Set(), entries = [];
    for (const item of data) {
      if (!item || !validSlug(item.slug) || seen.has(item.slug)) continue;
      const name = clean(item.name, 160), category = clean(item.category, 80).toLowerCase().replace(/^discovery$/, 'general').replace(/^software$/, 'tools');
      if (!name || !category) continue;
      seen.add(item.slug);
      entries.push({
        slug: item.slug, name, category, featured: item.featured !== false, icon: item.icon === true, starred: item.starred === true || item.starred === 'true',
        kind: item.kind === 'app' ? 'app' : 'tool',
        platforms: Array.isArray(item.platforms) ? [...new Set(item.platforms.filter(validSlug))] : [],
        description: clean(item.description, 220),
        tags: Array.isArray(item.tags) ? item.tags.filter(tag => typeof tag === 'string').map(tag => clean(tag, 50)).filter(Boolean).slice(0, 12) : [],
      });
    }
    if (data.length && !entries.length) throw new TypeError('No valid catalog entries');
    return entries;
  }
  function parseFavorites(value) {
    try {
      const parsed = JSON.parse(value || '[]');
      return new Set(Array.isArray(parsed) ? parsed.filter(validSlug) : []);
    } catch { return new Set(); }
  }
  function browseMode(search, hash = '') {
    const params = new URLSearchParams(search);
    return params.has('browse') || params.has('q') || params.has('category') || ['starred','favorites'].includes(params.get('view')) || hash === '#all-tools';
  }
  function readState(search) {
    const params = new URLSearchParams(search);
    return { query: (params.get('q') || '').slice(0, 100), category: (params.get('category') || '').trim().toLowerCase().replace(/^discovery$/, 'general').replace(/^software$/, 'tools').slice(0, 80), favoritesOnly: ['starred','favorites'].includes(params.get('view')) };
  }
  function writeState(search, state) {
    const params = new URLSearchParams(search);
    for (const [key, value] of [['q', state.query], ['category', state.category], ['view', state.favoritesOnly ? 'starred' : '']]) {
      if (value) params.set(key, String(value)); else params.delete(key);
    }
    return params.toString();
  }
  function filterCatalog(entries, state, favorites = new Set()) {
    const q = normalize(state.query);
    const tokens = q.split(/\s+/).filter(Boolean);
    const category = normalize(state.category);
    function rank(entry) {
      const name = normalize(entry.name), slug = normalize(entry.slug);
      if (!q) return 0;
      if (name === q || slug === q) return 0;
      if (name.startsWith(q)) return 1;
      if (tokens.every(token => name.includes(token))) return 2;
      return 3;
    }
    return entries.filter(entry => {
      if (state.favoritesOnly && !entry.starred) return false;
      if (category && normalize(entry.category) !== category) return false;
      const haystack = normalize([entry.name, entry.slug, entry.category, entry.description, ...(entry.tags || [])].join(' '));
      return tokens.every(token => haystack.includes(token));
    }).sort((a, b) => rank(a) - rank(b) || Number(Boolean(b.starred)) - Number(Boolean(a.starred)) || a.name.localeCompare(b.name, undefined, { sensitivity: 'base' }));
  }
  function splitCatalog(entries) {
    return { tools: entries.filter(entry => entry.kind !== 'app'), apps: entries.filter(entry => entry.kind === 'app') };
  }
  function platformTools(entries, platform) {
    return entries.filter(entry => entry.kind !== 'app' && (entry.platforms || []).includes(platform));
  }
  function toolCategories(entries) {
    const counts = new Map();
    for (const entry of entries) {
      if (entry.kind === 'app' || entry.category === 'general') continue;
      counts.set(entry.category, (counts.get(entry.category) || 0) + 1);
    }
    return [...counts].sort(([a], [b]) => a.localeCompare(b)).map(([name, count]) => ({ name, count }));
  }
  const api = { validateCatalog, parseFavorites, readState, writeState, filterCatalog, splitCatalog, toolCategories, platformTools, browseMode };
  if (typeof module === 'object' && module.exports) module.exports = api;
  else root.KyroCollection = api;
})(globalThis);
