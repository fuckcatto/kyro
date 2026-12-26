/* Pure collection model; shared by the page and offline regression tests. */
(function (root) {
  'use strict';
  const slugPattern = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;
  const reserved = new Set(['collection', 'scripts', 'assets', 'support', '404', 'tests', 'configs']);
  const validSlug = value => typeof value === 'string' && value.length <= 100 && slugPattern.test(value) && !reserved.has(value);
  const normalize = value => String(value ?? '').normalize('NFKD').replace(/\p{M}/gu, '').trim().toLowerCase();
  const clean = (value, limit) => typeof value === 'string' ? value.trim().slice(0, limit) : '';
  const iconId = value => /^(?:[1-9]|[1-9][0-9]|100)$/.test(typeof value === 'string' || Number.isInteger(value) ? String(value) : '') ? String(value) : '';
  function validateCatalog(data) {
    if (!Array.isArray(data)) throw new TypeError('Invalid catalog');
    const seen = new Set(), entries = [];
    for (const item of data) {
      if (!item || !validSlug(item.slug) || seen.has(item.slug)) continue;
      const name = clean(item.name, 160), category = clean(item.category, 80).toLowerCase().replace(/^discovery$/, 'general').replace(/^software$/, 'tools');
      if (!name || !category) continue;
      seen.add(item.slug);
      entries.push({
        slug: item.slug, name, category, featured: item.featured !== false, icon: item.icon === true, iconId: iconId(item.icon), subcategory: clean(item.subcategory, 80), starred: item.starred === true || (typeof item.starred === 'string' && item.starred.trim().toLowerCase() === 'true'),
        kind: item.kind === 'app' ? 'app' : 'tool', unavailable: item.unavailable === true,
        platforms: Array.isArray(item.platforms) ? [...new Set(item.platforms.filter(validSlug))] : [],
        description: clean(item.description, 220),
        tags: Array.isArray(item.tags) ? item.tags.filter(tag => typeof tag === 'string').map(tag => clean(tag, 50)).filter(Boolean).slice(0, 12) : [],
      });
    }
    if (data.length && !entries.length) throw new TypeError('No valid catalog entries');
    return entries;
  }
  function browseMode(search, hash = '') {
    const params = new URLSearchParams(search);
    return params.has('browse') || params.has('q') || params.has('category') || ['starred','favorites'].includes(params.get('view')) || hash === '#all-tools';
  }
  function readState(search) {
    const params = new URLSearchParams(search);
    return { query: (params.get('q') || '').slice(0, 100), category: (params.get('category') || '').trim().toLowerCase().replace(/^software$/, 'tools').slice(0, 80), favoritesOnly: ['starred','favorites'].includes(params.get('view')) };
  }
  function writeState(search, state) {
    const params = new URLSearchParams(search);
    for (const [key, value] of [['q', state.query], ['category', state.category], ['view', state.favoritesOnly ? 'starred' : '']]) {
      if (value) params.set(key, String(value)); else params.delete(key);
    }
    return params.toString();
  }
  function filterCatalog(entries, state) {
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
      if (category && category !== 'discovery' && normalize(entry.category) !== category) return false;
      const haystack = normalize([entry.name, entry.slug, entry.category, entry.subcategory, entry.description, ...(entry.tags || [])].join(' '));
      return tokens.every(token => haystack.includes(token));
    }).sort((a, b) => rank(a) - rank(b) || Number(Boolean(b.starred)) - Number(Boolean(a.starred)) || a.name.localeCompare(b.name, undefined, { sensitivity: 'base' }));
  }
  function groupTools(entries) {
    const groups = new Map();
    const other = [];
    for (const entry of entries) {
      const label = entry.subcategory?.trim();
      if (!label) { other.push(entry); continue; }
      const key = normalize(label);
      if (!groups.has(key)) groups.set(key, { name: label, entries: [] });
      groups.get(key).entries.push(entry);
    }
    if (!groups.size) return [{ name: '', entries }];
    const sorted = [...groups.values()].sort((a, b) => a.name.localeCompare(b.name, undefined, { sensitivity: 'base' }));
    if (other.length) {
      const existing = groups.get('other');
      if (existing) existing.entries.push(...other);
      else sorted.push({ name: 'Other', entries: other });
    }
    return sorted;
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
  const api = { validateCatalog, iconId, groupTools, readState, writeState, filterCatalog, splitCatalog, toolCategories, platformTools, browseMode };
  if (typeof module === 'object' && module.exports) module.exports = api;
  else root.KyroCollection = api;
})(globalThis);
