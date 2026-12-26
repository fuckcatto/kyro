/* Collection browser. The generated catalog is read-only. */
(() => {
  'use strict';
  const { validateCatalog, groupTools, iconId, readState, writeState, filterCatalog, splitCatalog, toolCategories, platformTools, browseMode } = KyroCollection;
  const platform = document.body.dataset.platform || '';
  const platformName = document.body.dataset.platformName || '';
  const $ = id => document.getElementById(id);
  const isCollection = document.body.dataset.page === 'collection';
  let onHub = isCollection && !browseMode(location.search, location.hash);
  const showAllApps = () => isCollection && onHub && new URLSearchParams(location.search).get('apps') === 'all';
  function showView() {
    if (!isCollection) return;
    const all = showAllApps();
    $('hub').hidden = !onHub;
    $('browser').hidden = onHub;
    $('browser-back').hidden = onHub && !all;
    $('hub').querySelector('h1').textContent = all ? 'All apps' : 'Collection';
    $('hub').querySelector('.hub-search').hidden = all;
    $('hub').querySelector('.quick-links').hidden = all;
    $('apps-title').hidden = all;
    $('apps-section').querySelector('.section-heading').hidden = all;
    $('tools-section').hidden = all || status !== 'ready';
    if (all) $('view-all-apps').hidden = true;
  }
  let items = [], apps = [], status = 'loading', state = readState(location.search), loading = false;
  showView();
  const star = '<svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="m12 3 2.8 5.7 6.2.9-4.5 4.4 1.1 6.2-5.6-3-5.6 3 1.1-6.2L3 9.6l6.2-.9z"/></svg>';
  // Static outline icons sourced from 21st.dev; never interpolate catalog text into SVG.
  const glyphs = Object.freeze({
    "discovery": "<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 24 24\" width=\"20\" height=\"20\" aria-hidden=\"true\" focusable=\"false\" fill=\"none\"><g fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.75\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><circle cx=\"12\" cy=\"12\" r=\"10\"></circle><polygon points=\"16.24 7.76 14.12 14.12 7.76 16.24 9.88 9.88 16.24 7.76\"></polygon></g></svg>",
    "gaming": "<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 24 24\" width=\"20\" height=\"20\" aria-hidden=\"true\" focusable=\"false\" fill=\"none\"><path fill=\"none\" stroke=\"currentColor\" stroke-linecap=\"round\" stroke-linejoin=\"round\" stroke-width=\"1.75\" d=\"M6 11h4M8 9v4m7-1h.01M18 10h.01m-.69-5H6.68a4 4 0 0 0-3.978 3.59l-.017.152C2.604 9.416 2 14.456 2 16a3 3 0 0 0 3 3c1 0 1.5-.5 2-1l1.414-1.414A2 2 0 0 1 9.828 16h4.344a2 2 0 0 1 1.414.586L17 18c.5.5 1 1 2 1a3 3 0 0 0 3-3c0-1.545-.604-6.584-.685-7.258q-.01-.075-.017-.151A4 4 0 0 0 17.32 5\"/></svg>",
    "entertainment": "<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 24 24\" width=\"20\" height=\"20\" aria-hidden=\"true\" focusable=\"false\" fill=\"none\"><g fill=\"none\" stroke=\"currentColor\" stroke-linecap=\"round\" stroke-linejoin=\"round\" stroke-width=\"1.75\"><rect width=\"18\" height=\"18\" x=\"3\" y=\"3\" rx=\"2\"/><path d=\"M7 3v18M3 7.5h4M3 12h18M3 16.5h4M17 3v18m0-13.5h4m-4 9h4\"/></g></svg>",
    "privacy": "<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 24 24\" width=\"20\" height=\"20\" aria-hidden=\"true\" focusable=\"false\" fill=\"none\"><path fill=\"none\" stroke=\"currentColor\" stroke-linecap=\"round\" stroke-linejoin=\"round\" stroke-width=\"1.75\" d=\"M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z\"/></svg>",
    "tools": "<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 24 24\" width=\"20\" height=\"20\" aria-hidden=\"true\" focusable=\"false\" fill=\"none\"><g fill=\"none\" stroke=\"currentColor\" stroke-linecap=\"round\" stroke-linejoin=\"round\" stroke-width=\"1.75\"><rect width=\"18\" height=\"18\" x=\"3\" y=\"3\" rx=\"2\"/><path d=\"M3 9h18M9 21V9\"/></g></svg>",
    "default": "<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 24 24\" width=\"20\" height=\"20\" aria-hidden=\"true\" focusable=\"false\" fill=\"none\"><g fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.75\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><path d=\"M2.25 12.75V12A2.25 2.25 0 0 1 4.5 9.75h15A2.25 2.25 0 0 1 21.75 12v.75m-8.69-6.44-2.12-2.12a1.5 1.5 0 0 0-1.061-.44H4.5A2.25 2.25 0 0 0 2.25 6v12a2.25 2.25 0 0 0 2.25 2.25h15A2.25 2.25 0 0 0 21.75 18V9a2.25 2.25 0 0 0-2.25-2.25h-5.379a1.5 1.5 0 0 1-1.06-.44Z\"></path></g></svg>",
    "chevron": "<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 24 24\" width=\"20\" height=\"20\" aria-hidden=\"true\" focusable=\"false\" fill=\"none\"><g fill=\"none\" stroke=\"currentColor\" stroke-width=\"1.75\" stroke-linecap=\"round\" stroke-linejoin=\"round\"><path d=\"m9 18 6-6-6-6\" stroke=\"currentColor\"></path><path d=\"m9 18 6-6-6-6\" opacity=\"1\"></path></g></svg>"
  });
  function categoryIcon(category, custom) {
    const icon = document.createElement('span');
    icon.className = 'category-icon';
    icon.setAttribute('aria-hidden', 'true');
    const id = iconId(custom);
    icon.innerHTML = id ? '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><use href="../assets/icons.svg#i' + id + '"/></svg>' : Object.hasOwn(glyphs, category) && category !== 'chevron' ? glyphs[category] : glyphs.default;
    return icon;
  }
  function chevron() {
    const arrow = document.createElement('span');
    arrow.className = 'entry-arrow';
    arrow.setAttribute('aria-hidden', 'true');
    arrow.innerHTML = glyphs.chevron;
    return arrow;
  }
  const plural = (count, word) => count + ' ' + word + (count === 1 ? '' : 's');
  const titleCase = name => name.charAt(0).toUpperCase() + name.slice(1);
  function syncControls() {
    if (onHub) return;
    $('search').value = state.query;
    if (isCollection) {
      $('browse-title').textContent = state.favoritesOnly ? 'Starred' : state.category ? titleCase(state.category) : 'All tools';
    }
    $('clear-search').hidden = !state.query;
    $('category').value = state.category;
    const toggle = $('saved');
    const label = document.createElement('span');
    label.textContent = 'Starred';
    toggle.innerHTML = star;
    toggle.setAttribute('aria-pressed', String(state.favoritesOnly));
    toggle.append(label);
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
      const button = document.createElement(typeof action === 'string' ? 'a' : 'button');
      button.className = 'quiet-action';
      button.textContent = actionLabel;
      if (typeof action === 'string') button.href = action;
      else { button.type = 'button'; button.addEventListener('click', action); }
      wrapper.append(button);
    }
    $('results').append(wrapper);
  }
  function render() {
    if (onHub) {
      const message = $('hub-status');
      message.replaceChildren();
      if (status === 'loading') message.textContent = 'Loading collections…';
      if (status === 'ready' && showAllApps() && !apps.length) message.textContent = 'No apps have been added yet.';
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
    $('load-status').textContent = status === 'loading' ? 'Loading tools…' : '';
    $('results').setAttribute('aria-busy', String(status === 'loading'));
    if (status === 'loading') return;
    if (status === 'error') {
      empty('Could not load the collection.', 'Try again', load);
      return;
    }
    if (platform && apps.some(app => app.slug === platform && app.unavailable)) {
      empty('This collection is temporarily unavailable.', 'Browse all tools', '../collection/?browse=1');
      return;
    }
    const savedCount = items.filter(entry => entry.starred).length;
    const visible = filterCatalog(items, state);
    const baseCount = state.favoritesOnly ? savedCount : items.length;
    $('count').hidden = items.length === 0;
    $('count').textContent = visible.length === baseCount ? plural(visible.length, 'tool') : visible.length + ' of ' + plural(baseCount, 'tool');
    if (!visible.length) {
      if (!items.length) empty(platform ? 'No ' + platformName + ' tools yet.' : 'No tools have been added yet.', platform ? 'Browse all tools' : null, '../collection/?browse=1');
      else if (state.favoritesOnly && !savedCount) empty('No Kyro Picks yet.', 'Browse all tools', () => setState({ favoritesOnly: false, query: '', category: '' }));
      else empty('No matching tools.', 'Clear filters', () => setState({ query: '', category: '' }));
      return;
    }
    const fragment = document.createDocumentFragment();
    // In a scoped collection, only use sections explicitly provided by the catalog.
    // A search stays flat so ranked matches are not hidden in sections.
    const scoped = platform || (state.category && state.category !== 'discovery');
    const groups = scoped && !state.query.trim() ? groupTools(visible) : [{name: '', entries: visible}];
    for (const group of groups) {
      if (group.name) {
        const heading = document.createElement('h2');
        heading.className = 'tool-group-heading';
        heading.textContent = group.name;
        fragment.append(heading);
      }
      for (const item of group.entries) {
        const row = document.createElement('div');
        row.className = 'entry';
        const a = document.createElement('a');
        a.href = '../' + item.slug + '/';
        const label = document.createElement('span');
        label.className = 'entry-label';
        const name = document.createElement('span');
        name.className = 'entry-name';
        name.textContent = item.name;
        label.append(name);
        if (item.starred) {
          const pick = document.createElement('span');
          pick.className = 'kyro-pick';
          pick.title = 'Kyro Pick';
          pick.innerHTML = star;
          pick.setAttribute('aria-label', 'Kyro Pick');
          name.append(pick);
        }
        if (item.description) {
          const description = document.createElement('span');
          description.className = 'entry-description';
          description.textContent = item.description || titleCase(item.category);
          label.append(description);
        }
        a.append(categoryIcon(item.category, item.iconId), label);
        row.append(a);
        fragment.append(row);
      }
    }
    $('results').append(fragment);
  }
  function renderOverview() {
    const quick = $('tool-categories'), toolsSection = $('tools-section');
    const appList = $('apps-list'), appsSection = $('apps-section');
    const titleCase = name => name.charAt(0).toUpperCase() + name.slice(1);
    if (quick && toolsSection) {
      const categories = [{name: 'discovery', count: items.length}, ...toolCategories(items)];
      toolsSection.hidden = showAllApps();
      quick.replaceChildren();
      for (const category of categories) {
        const link = document.createElement('a');
        link.className = 'category-link';
        link.href = category.name === 'discovery' ? '?browse=1&category=discovery' : '?browse=1&category=' + encodeURIComponent(category.name);
        link.setAttribute('aria-label', 'Browse ' + category.name + ' tools');
        const title = document.createElement('span');
        title.className = 'category-name';
        title.textContent = titleCase(category.name);
        link.append(categoryIcon(category.name), title);
        quick.append(link);
      }
    }
    if (appList && appsSection) {
      const all = showAllApps();
      const featured = apps.filter(item => item.featured).slice(0,4);
      appsSection.hidden = apps.length === 0;
      appList.replaceChildren();
      const more = $('view-all-apps');
      if (more) { more.hidden = all || apps.length <= featured.length; more.textContent = 'View all apps'; more.href = '?apps=all'; }
      const icons = Object.fromEntries(apps.filter(item => item.icon).map(item => [item.slug, '../configs/apps/' + item.slug + '/icon.svg']));
      for (const item of (all ? apps : featured)) {
        const link = document.createElement('a');
        link.className = 'app-card';
        link.dataset.app = item.slug;
        link.href = '../' + item.slug + '/';
        if (Object.hasOwn(icons, item.slug)) {
          const icon = document.createElement('img');
          icon.className = 'app-icon';
          icon.src = icons[item.slug];
          icon.alt = '';
          icon.width = 38;
          icon.height = 38;
          const mark = document.createElement('span');
          mark.className = 'app-mark';
          icon.addEventListener('error', () => mark.replaceChildren(categoryIcon(item.category)), {once: true});
          mark.append(icon);
          link.append(mark);
        } else {
          link.append(categoryIcon(item.category, item.iconId));
        }
        const name = document.createElement('span');
        name.className = 'app-name';
        name.textContent = item.name;
        link.append(name);
        appList.append(link);
      }
    }
  }
  function updateCategories() {
    const select = $('category');
    select.replaceChildren(new Option('All categories', ''));
    // Keep the Discovery deep link selected rather than visually pretending it is a different filter.
    if (isCollection && state.category === 'discovery') select.append(new Option('Discovery', 'discovery'));
    const categories = [...new Set(items.map(entry => entry.category))].sort();
    for (const category of categories) select.append(new Option(category.charAt(0).toUpperCase() + category.slice(1), category));
    if (!categories.includes(state.category) && state.category !== 'discovery') state.category = '';
    select.hidden = categories.length <= 1 && state.category !== 'discovery';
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
  $('saved').addEventListener('click', () => setState({ favoritesOnly: !state.favoritesOnly }));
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
    if (status === 'ready') { renderOverview(); updateCategories(); }
    syncControls();
    render();
  });
  syncControls();
  load();
})();
