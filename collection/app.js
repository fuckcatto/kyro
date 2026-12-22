/* Collection browser. Catalog mutations remain manual in catalog.json. */
(() => {
  'use strict';
  const { validateCatalog, parseFavorites, readState, writeState, filterCatalog, splitCatalog, toolCategories, platformTools, browseMode } = KyroCollection;
  const platform = document.body.dataset.platform || '';
  const platformName = document.body.dataset.platformName || '';
  const $ = id => document.getElementById(id);
  const favoriteKey = 'kyro:favorites';
  const isCollection = document.body.dataset.page === 'collection';
  let onHub = isCollection && !browseMode(location.search, location.hash);
  function showView() {
    if (!isCollection) return;
    $('hub').hidden = !onHub;
    $('browser').hidden = onHub;
  }
  showView();
  let items = [], apps = [], status = 'loading', state = readState(location.search), loading = false;
  let favorites = new Set();
  function readFavorites() {
    try { favorites = parseFavorites(localStorage.getItem(favoriteKey)); } catch {}
  }
  readFavorites();
  const star = '<svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="m12 3 2.8 5.7 6.2.9-4.5 4.4 1.1 6.2-5.6-3-5.6 3 1.1-6.2L3 9.6l6.2-.9z"/></svg>';
  const plural = (count, word) => count + ' ' + word + (count === 1 ? '' : 's');
  function syncControls() {
    if (onHub) return;
    $('search').value = state.query;
    if (isCollection) {
      $('browse-title').textContent = state.favoritesOnly ? 'Favorites' : 'All tools';
    }
    $('clear-search').hidden = !state.query;
    $('category').value = state.category;
    $('all').setAttribute('aria-pressed', String(!state.favoritesOnly));
    $('saved').setAttribute('aria-pressed', String(state.favoritesOnly));
    const savedCount = items.filter(item => favorites.has(item.slug)).length;
    $('saved').textContent = savedCount ? 'Favorites (' + savedCount + ')' : 'Favorites';
  }
  function setState(patch, updateUrl = true) {
    state = { ...state, ...patch };
    if (updateUrl) {
      const params = new URLSearchParams(writeState(location.search, state));
      if (isCollection && !onHub) params.set('browse', '1');
      const search = params.toString();
      const next = location.pathname + (search ? '?' + search : '') + location.hash;
      if (next !== location.pathname + location.search + location.hash) history.replaceState(history.state, '', next);
    }
    syncControls();
    render();
  }
  function empty(message, actionLabel, action) {
    const wrapper = document.createElement('div');
    wrapper.className = 'empty';
    const p = document.createElement('p');
    p.textContent = message;
    wrapper.append(p);
    if (actionLabel) {
      const button = document.createElement('button');
      button.className = 'quiet-action';
      button.textContent = actionLabel;
      button.addEventListener('click', action);
      wrapper.append(button);
    }
    $('results').append(wrapper);
  }
  function render() {
    if (onHub) {
      const message = $('hub-status');
      message.replaceChildren();
      if (status === 'loading') message.textContent = 'Loading collections…';
      if (status === 'error') {
        const retry = document.createElement('button');
        retry.className = 'quiet-action';
        retry.textContent = 'Could not load collections. Try again';
        retry.addEventListener('click', load);
        message.append(retry);
      }
      return;
    }
    $('browse-controls').hidden = status !== 'ready' || !items.length;
    $('results').replaceChildren();
    if (status === 'loading') {
      $('count').textContent = 'Loading…';
      $('results').setAttribute('aria-busy', 'true');
      return;
    }
    $('results').setAttribute('aria-busy', 'false');
    if (status === 'error') {
      $('count').textContent = 'Unavailable';
      empty('Could not load the collection.', 'Try again', load);
      return;
    }
    const savedCount = items.filter(entry => favorites.has(entry.slug)).length;
    const visible = filterCatalog(items, state, favorites);
    const baseCount = state.favoritesOnly ? savedCount : items.length;
    $('count').hidden = items.length === 0;
    $('count').textContent = visible.length === baseCount ? plural(visible.length, 'tool') : visible.length + ' of ' + plural(baseCount, 'tool');
    if (!visible.length) {
      if (!items.length) empty(platform ? 'No ' + platformName + ' tools yet.' : 'The collection is empty.');
      else if (state.favoritesOnly && !savedCount) empty('Your favorites will appear here.', 'Browse collection', () => setState({ favoritesOnly: false, query: '', category: '' }));
      else empty('No matching tools.', 'Clear filters', () => setState({ query: '', category: '' }));
      return;
    }
    for (const item of visible) {
      const row = document.createElement('div');
      row.className = 'entry';
      const a = document.createElement('a');
      a.href = '../' + item.slug + '/';
      const label = document.createElement('span');
      label.className = 'entry-label';
      const name = document.createElement('span');
      name.className = 'entry-name';
      name.textContent = item.name;
      const category = document.createElement('small');
      category.textContent = item.category;
      label.append(name, category);
      if (item.description) {
        const description = document.createElement('span');
        description.className = 'entry-description';
        description.textContent = item.description;
        label.append(description);
      }
      const arrow = document.createElement('span');
      arrow.className = 'entry-arrow';
      arrow.textContent = '→';
      arrow.setAttribute('aria-hidden', 'true');
      a.append(label, arrow);
      const button = document.createElement('button');
      button.className = 'star';
      button.innerHTML = star;
      function updateFavorite() {
        const saved = favorites.has(item.slug);
        button.setAttribute('aria-pressed', String(saved));
        button.setAttribute('aria-label', (saved ? 'Remove favorite: ' : 'Add favorite: ') + item.name);
        button.title = saved ? 'Remove favorite' : 'Add favorite';
      }
      updateFavorite();
      button.addEventListener('click', () => {
        if (favorites.has(item.slug)) favorites.delete(item.slug); else favorites.add(item.slug);
        try { localStorage.setItem(favoriteKey, JSON.stringify([...favorites])); } catch {}
        syncControls();
        if (state.favoritesOnly) {
          const index = visible.indexOf(item);
          render();
          const buttons = $('results').querySelectorAll('.star');
          (buttons[Math.min(index, buttons.length - 1)] || $('saved')).focus();
        } else updateFavorite();
      });
      row.append(a, button);
      $('results').append(row);
    }
  }
  function renderOverview() {
    const quick = $('tool-categories'), toolsSection = $('tools-section');
    const appList = $('apps-list'), appsSection = $('apps-section');
    const titleCase = name => name.charAt(0).toUpperCase() + name.slice(1);
    if (quick && toolsSection) {
      const categories = toolCategories(items);
      toolsSection.hidden = categories.length === 0;
      quick.replaceChildren();
      for (const category of categories) {
        const link = document.createElement('a');
        link.className = 'category-link';
        link.href = '?browse=1&category=' + encodeURIComponent(category.name);
        link.setAttribute('aria-label', 'Browse ' + category.name + ' tools');
        const title = document.createElement('span');
        title.textContent = titleCase(category.name);
        const arrow = document.createElement('span');
        arrow.className = 'entry-arrow';
        arrow.setAttribute('aria-hidden', 'true');
        arrow.textContent = '›';
        link.append(title, arrow);
        quick.append(link);
      }
    }
    if (appList && appsSection) {
      appsSection.hidden = apps.length === 0;
      appList.replaceChildren();
      const icons = { steam: '../assets/steam.svg', discord: '../assets/discord.svg' };
      for (const item of apps) {
        const link = document.createElement('a');
        link.className = 'app-card';
        link.href = '../' + item.slug + '/';
        if (Object.hasOwn(icons, item.slug)) {
          const icon = document.createElement('img');
          icon.className = 'app-icon';
          icon.src = icons[item.slug];
          icon.alt = '';
          icon.width = 32;
          icon.height = 32;
          link.append(icon);
        }
        const name = document.createElement('span');
        name.className = 'app-name';
        name.textContent = item.name;
        const arrow = document.createElement('span');
        arrow.className = 'entry-arrow';
        arrow.textContent = '→';
        arrow.setAttribute('aria-hidden', 'true');
        link.append(name, arrow);
        appList.append(link);
      }
    }
  }
  function updateCategories() {
    const select = $('category');
    select.replaceChildren(new Option('All categories', ''));
    const categories = [...new Set(items.map(entry => entry.category))].sort();
    for (const category of categories) select.append(new Option(category.charAt(0).toUpperCase() + category.slice(1), category));
    if (!categories.includes(state.category)) state.category = '';
    select.hidden = categories.length <= 1;
  }
  async function load() {
    if (loading) return;
    loading = true;
    status = 'loading';
    render();
    try {
      const signal = typeof AbortSignal !== 'undefined' && typeof AbortSignal.timeout === 'function' ? AbortSignal.timeout(10000) : undefined;
      const response = await fetch('../catalog.json', { signal, cache: 'no-cache' });
      if (!response.ok) throw new Error('Catalog unavailable');
      const parsed = splitCatalog(validateCatalog(await response.json()));
      if (platform && !parsed.apps.some(app => app.slug === platform)) throw new Error('Unknown app collection');
      items = platform ? platformTools(parsed.tools, platform) : parsed.tools;
      apps = parsed.apps;
      status = 'ready';
      renderOverview();
      updateCategories();
      setState({}, !onHub);
    } catch {
      status = 'error';
      render();
    } finally { loading = false; }
  }
  $('all').addEventListener('click', () => setState({ favoritesOnly: false }));
  $('saved').addEventListener('click', () => setState({ favoritesOnly: true }));
  $('category').addEventListener('change', event => setState({ category: event.target.value }));
  $('search').addEventListener('input', event => setState({ query: event.target.value.slice(0, 100) }));
  $('clear-search').addEventListener('click', () => { setState({ query: '' }); $('search').focus(); });
  document.addEventListener('keydown', event => {
    if (event.key === '/' && !event.ctrlKey && !event.metaKey && !event.altKey && !event.target?.matches?.('input,textarea,select,[contenteditable]')) {
      event.preventDefault();
      (onHub ? $('hub-search') : $('search'))?.focus();
    } else if (event.key === 'Escape' && document.activeElement === $('search') && state.query) {
      setState({ query: '' });
    }
  });
  addEventListener('popstate', () => {
    onHub = isCollection && !browseMode(location.search, location.hash);
    showView();
    state = readState(location.search);
    syncControls();
    render();
  });
  addEventListener('storage', event => { if (event.key === favoriteKey || event.key === null) { readFavorites(); syncControls(); render(); } });
  addEventListener('pageshow', event => { if (event.persisted) { readFavorites(); syncControls(); render(); } });
  syncControls();
  load();
})();
