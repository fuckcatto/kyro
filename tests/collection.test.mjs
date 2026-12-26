import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import model from '../collection/model.js';
const { validateCatalog, readState, writeState, filterCatalog, splitCatalog, toolCategories, platformTools, browseMode } = model;
const entries=validateCatalog([
  {slug:'alpha',name:'Alpha',category:'tools',description:'Desktop editor',tags:['free','creative']},
  {slug:'alpha-studio',name:'Alpha Studio',category:'tools',description:'Design tools'},
  {slug:'cafe',name:'Café',category:'discovery',description:'Digital library',tags:['books']},
  {slug:'zebra',name:'Zebra',category:'gaming',description:'Indie games'}
]);
const state={query:'',category:'',favoritesOnly:false};
test('validates catalog and ignores duplicate/unsafe or malformed entries',()=>{
  assert.deepEqual(validateCatalog([...entries,{slug:'../escape',name:'Bad',category:'gaming'},entries[0],{slug:'missing',name:'',category:'x'}]).map(x=>x.slug),entries.map(x=>x.slug));
  assert.throws(()=>validateCatalog(null));assert.throws(()=>validateCatalog([{slug:'collection',name:'Invalid',category:'x'}]));
  assert.deepEqual(validateCatalog([]),[]);
});
test('searches across words, tags, description, category and accents',()=>{
  assert.deepEqual(filterCatalog(entries,{...state,query:'alpha editor'}).map(x=>x.slug),['alpha']);
  assert.deepEqual(filterCatalog(entries,{...state,query:'books cafe'}).map(x=>x.slug),['cafe']);
  assert.deepEqual(filterCatalog(entries,{...state,query:'creative free'}).map(x=>x.slug),['alpha']);
  assert.equal(filterCatalog(entries,{...state,query:'alpha'})[0].slug,'alpha');
});
test('combines starred and category filters and preserves original data',()=>{
  assert.deepEqual(filterCatalog(entries,{...state,category:'tools',favoritesOnly:true}).map(x=>x.slug),[]);
  assert.deepEqual(filterCatalog(entries,{...state,query:'missing'}),[]);
  assert.deepEqual(entries.map(x=>x.slug),['alpha','alpha-studio','cafe','zebra']);
});
test('restores filters from URL and retains unrelated URL parameters',()=>{
  const initial='?view=favorites&q=alpha+studio&category=Tools&ref=discord';
  const restored=readState(initial);
  assert.deepEqual(restored,{query:'alpha studio',category:'tools',favoritesOnly:true});
  const updated=writeState(initial,{query:'',category:'',favoritesOnly:false});
  assert.equal(updated,'ref=discord');
  assert.equal(readState('?q='+'a'.repeat(500)).query.length,100);
});
test('page uses separate scripts and has accessible search, filters, results and clear button',()=>{
  const html=fs.readFileSync(new URL('../collection/index.html',import.meta.url),'utf8');
  for(const id of ['search','clear-search','saved','category','count','results'])assert.match(html,new RegExp('id="'+id+'"'));
  assert.match(html,/aria-label="Clear search"/);
  assert.match(html,/role="status"/);
  assert.ok(html.indexOf('src="./model.js?v=')<html.indexOf('src="./app.js?v='));
  assert.match(html,/src="\.\.\/background\.js(?:\?[^"]*)?"/);
});
test('current catalog loads without dropping its manually selected resources',()=>{
  const actual=JSON.parse(fs.readFileSync(new URL('../catalog.json',import.meta.url),'utf8'));
  assert.equal(validateCatalog(actual).length,actual.length);
});

test('apps are separate from the searchable tool catalog',()=>{
  const sample=validateCatalog([{slug:'a',name:'A',category:'tools'},{slug:'b',name:'B',category:'gaming',kind:'app'},{slug:'c',name:'C',category:'tools',kind:'tool'}]);
  const split=splitCatalog(sample);
  assert.deepEqual(split.tools.map(x=>x.slug),['a','c']);
  assert.deepEqual(split.apps.map(x=>x.slug),['b']);
  assert.deepEqual(toolCategories(sample),[{name:'tools',count:2}]);
  assert.deepEqual(filterCatalog(split.tools,{query:'B',category:'',favoritesOnly:false}),[]);
});
test('collection starts with an uncluttered hub and separate browse view',()=>{
  const html=fs.readFileSync(new URL('../collection/index.html',import.meta.url),'utf8');
  assert.match(html,/id="hub"/);
  assert.match(html,/id="browser" hidden/);
  assert.match(html,/href="\?browse=1"/);
  assert.match(html,/href="\?browse=1&amp;view=starred"/);
  assert.match(html,/name="browse" value="1"/);
  assert.ok(html.indexOf('id="apps-section"')<html.indexOf('id="tools-section"'));
  assert.equal(browseMode(''),false);
  for(const query of ['?browse=1','?q=alpha','?category=tools','?view=favorites']) assert.equal(browseMode(query),true);
  assert.equal(browseMode('','#all-tools'),true);
  const actual=splitCatalog(validateCatalog(JSON.parse(fs.readFileSync(new URL('../catalog.json',import.meta.url),'utf8'))));
  assert.ok(actual.apps.some(x=>x.slug==='steam'));
  assert.ok(actual.apps.some(x=>x.slug==='discord'));
  assert.ok(!actual.tools.some(x=>x.slug==='steam'||x.slug==='discord'));
});

test('platform collection includes only tools assigned to that app',()=>{
  const sample=validateCatalog([
    {slug:'steam',name:'Steam',category:'gaming',kind:'app'},
    {slug:'discord',name:'Discord',category:'communication',kind:'app'},
    {slug:'one',name:'One',category:'tools',platforms:['steam']},
    {slug:'two',name:'Two',category:'tools',platforms:['discord']},
    {slug:'both',name:'Both',category:'tools',platforms:['steam','discord']},
    {slug:'neither',name:'Neither',category:'tools'}
  ]);
  assert.deepEqual(platformTools(sample,'steam').map(x=>x.slug),['one','both']);
  assert.deepEqual(platformTools(sample,'discord').map(x=>x.slug),['two','both']);
  assert.equal(splitCatalog(sample).tools.length,4);
});
test('app routes use the collection UI instead of an outbound link',()=>{
  for(const slug of ['steam','discord']){
    const html=fs.readFileSync(new URL('../'+slug+'/index.html',import.meta.url),'utf8');
    assert.ok(html.includes('data-platform="'+slug+'"'));
    assert.match(html,/href="\.\.\/collection\/"/);
    assert.match(html,/src="\.\.\/collection\/app\.js\?v=[^"]+"/);
    for(const id of ['search','clear-search','saved','category','count','results']) assert.ok(html.includes('id="'+id+'"'));
    assert.doesNotMatch(html,/class="open"/);
  }
});

test('all public pages share the design tokens, theme, and local favicon',()=>{
  const catalog=JSON.parse(fs.readFileSync(new URL('../catalog.json',import.meta.url),'utf8'));
  const paths=['index.html','404.html','collection/index.html',...catalog.map(item=>item.slug+'/index.html')];
  for(const path of paths){
    const html=fs.readFileSync(new URL('../'+path,import.meta.url),'utf8');
    assert.match(html,/assets\/site\.css\?v=[^"]+"/,path);
    assert.match(html,/assets\/favicon\.svg/,path);
    assert.match(html,/name="theme-color" content="#030204"/,path);
    assert.match(html,/class="bg"/,path);
    assert.match(html,/background\.js/,path);
  }
});
test('resource pages keep one Open button and provide a Collection return link',()=>{
  const catalog=JSON.parse(fs.readFileSync(new URL('../catalog.json',import.meta.url),'utf8'));
  for(const item of catalog.filter(item=>item.kind!=='app')){
    const html=fs.readFileSync(new URL('../'+item.slug+'/index.html',import.meta.url),'utf8');
    assert.equal((html.match(/class="open"/g)||[]).length,1);
    assert.match(html,/href="\.\.\/collection\/"/);
    assert.match(html,/<h1>[^<]+<\/h1>/);
  }
});
test('404 uses the deployment base and one useful recovery route',()=>{
  const html=fs.readFileSync(new URL('../404.html',import.meta.url),'utf8');
  assert.match(html,/<base href="\/">/);
  assert.match(html,/github\.io/);
  assert.match(html,/href="\.\/collection\/"/);
  assert.doesNotMatch(html,/href="\/collection\/"/);
});
test('browse controls have one Starred action, not duplicate mode buttons',()=>{
  for(const path of ['collection/index.html','steam/index.html','discord/index.html']){
    const html=fs.readFileSync(new URL('../'+path,import.meta.url),'utf8');
    assert.equal((html.match(/id="saved"/g)||[]).length,1);
    assert.doesNotMatch(html,/id="all"/);
    assert.match(html,/id="load-status"/);
    assert.match(html,/aria-label="Category"/);
  }
});

test('Kyro Picks accept string and boolean flags and filter exclusively by curated stars',()=>{
 const sample=validateCatalog([{slug:'a',name:'A',category:'tools',starred:'false'},{slug:'b',name:'B',category:'tools',starred:'true'},{slug:'c',name:'C',category:'tools',starred:true}]);
 assert.deepEqual(sample.map(x=>x.starred),[false,true,true]);
 assert.deepEqual(filterCatalog(sample,state).map(x=>x.slug),['b','c','a']);
 assert.deepEqual(filterCatalog(sample,{...state,favoritesOnly:true},new Set(['a'])).map(x=>x.slug),['b','c']);
});

test('Starred deep links and legacy Discovery normalization',()=>{assert.equal(readState('?view=starred').favoritesOnly,true);assert.equal(readState('?category=discovery').category,'discovery');assert.equal(toolCategories(validateCatalog([{slug:'x',name:'X',category:'discovery'}])).length,0);});

test('legacy software category maps to Tools',()=>{assert.equal(readState('?category=software').category,'tools');assert.equal(validateCatalog([{slug:'x',name:'X',category:'software'}])[0].category,'tools');});

test('Discovery includes every tool regardless of category',()=>{assert.equal(filterCatalog(entries,{...state,category:'discovery'}).length,entries.length);});

test('icon numbers are canonical and invalid values use the normal glyph',()=>{
  for(const [input,wanted] of [['1','1'],[100,'100'],['23','23'],[true,''],['0',''],['101',''],['01',''],['../x',''],['<svg>','']]) assert.equal(model.iconId(input),wanted);
  const entry=validateCatalog([{slug:'demo',name:'Demo',category:'gaming',subcategory:' Game libraries ',icon:'12'}])[0];
  assert.equal(entry.iconId,'12');assert.equal(entry.subcategory,'Game libraries');
});
test('sections come from metadata, combine case variants and retain ungrouped tools',()=>{
  const grouped=model.groupTools(validateCatalog([
    {slug:'a',name:'A',category:'gaming',subcategory:'Libraries'},
    {slug:'b',name:'B',category:'gaming',subcategory:'libraries'},
    {slug:'c',name:'C',category:'gaming',subcategory:'Editors'},
    {slug:'d',name:'D',category:'gaming'}
  ]));
  assert.deepEqual(grouped.map(g=>[g.name,g.entries.map(x=>x.slug)]),[['Editors',['c']],['Libraries',['a','b']],['Other',['d']]]);
  assert.equal(model.groupTools(entries)[0].name,'');
});
test('all 100 documented icon IDs map to unique valid sprite symbols',()=>{
  const icons=JSON.parse(fs.readFileSync('assets/icons.json','utf8'));
  const sprite=fs.readFileSync('assets/icons.svg','utf8');
  assert.equal(icons.length,100);
  assert.equal(new Set(icons.map(i=>i.name)).size,100);
  assert.deepEqual(icons.map(i=>i.id),Array.from({length:100},(_,i)=>String(i+1)));
  assert.equal((sprite.match(/<symbol /g)||[]).length,100);
  for(const i of icons)assert.ok(sprite.includes('id="i'+i.id+'"'));
});
