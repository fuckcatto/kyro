(() => {
  'use strict';
  const list = document.getElementById('icon-list'), query = document.getElementById('icon-search');
  const field = document.getElementById('icon-copy'), status = document.getElementById('icon-status');
  let icons = [], selected = '';
  function render() {
    list.replaceChildren();
    const match = query.value.trim().toLowerCase();
    const visible = icons.filter(i => !match || (/^\d+$/.test(match) ? i.id === match : [i.name,i.group].some(s => s.toLowerCase().includes(match))));
    status.textContent = visible.length + ' of ' + icons.length + ' icons';
    const families = new Map();
    for (const i of visible) {
      if (!families.has(i.group)) {
        const section = document.createElement('section'), h = document.createElement('h2'), grid = document.createElement('div');
        section.className = 'icon-family'; h.textContent = i.group; grid.className = 'icon-grid';
        section.append(h,grid); list.append(section); families.set(i.group,grid);
      }
      const button = document.createElement('button');
      button.type = 'button'; button.className = 'icon-tile'; button.dataset.icon = i.id;
      button.setAttribute('aria-label','Copy icon '+i.id+', '+i.name);
      button.setAttribute('aria-pressed',String(selected===i.id));
      const glyph = document.createElementNS('http://www.w3.org/2000/svg','svg');
      for (const [k,v] of Object.entries({viewBox:'0 0 24 24',fill:'none',stroke:'currentColor','stroke-width':'1.75','stroke-linecap':'round','stroke-linejoin':'round','aria-hidden':'true'})) glyph.setAttribute(k,v);
      const use = document.createElementNS('http://www.w3.org/2000/svg','use');
      use.setAttribute('href','../../assets/icons.svg#i'+i.id); glyph.append(use);
      const number = document.createElement('span'), name = document.createElement('span');
      number.className='icon-number'; number.textContent='#'+i.id; name.className='icon-name';name.textContent=i.name;
      button.append(glyph,number,name);
      button.addEventListener('click', async () => {
        selected = i.id;
        field.value = '"icon": "'+i.id+'"';
        list.querySelectorAll('.icon-tile').forEach(el=>el.setAttribute('aria-pressed',String(el.dataset.icon===selected)));
        try { await navigator.clipboard.writeText(field.value); status.textContent='Copied '+field.value; }
        catch { field.focus(); field.select(); status.textContent='Icon field selected. Copy it to your JSON.'; }
      });
      families.get(i.group).append(button);
    }
  }
  query.addEventListener('input',render);
  fetch('../../assets/icons.json').then(r=>{if(!r.ok)throw Error();return r.json()}).then(data=>{
    icons=data.filter(i=>i && /^(?:[1-9]|[1-9][0-9]|100)$/.test(i.id) && typeof i.name==='string' && typeof i.group==='string');
    render();
  }).catch(()=>{status.textContent='Could not load the library. Refresh to try again.';});
})();
