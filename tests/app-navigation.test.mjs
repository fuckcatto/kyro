import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
import model from '../collection/model.js';
const source = fs.readFileSync(new URL('../collection/app.js', import.meta.url), 'utf8');
class Element {
  constructor() { this.children=[]; this.handlers={}; this.attrs={}; this.hidden=false; this.dataset={}; this.value=''; this.textContent=''; this.queries={}; }
  append(...nodes) { for (const n of nodes) this.children.push(...(n.fragment ? n.children : [n])); }
  replaceChildren(...nodes) { this.children=[]; this.append(...nodes); }
  querySelector(sel) { return this.queries[sel] ??= new Element(); }
  setAttribute(name,value) { this.attrs[name]=value; }
  addEventListener(name,fn) { this.handlers[name]=fn; }
  focus() {}
}
const apps = ['steam','discord','spotify','roblox','youtube'].map((slug) => ({slug,name:slug,category:'tools',kind:'app',featured:slug!=='youtube',icon:true}));
const tools = [
  {slug:'example-one',name:'Example One',category:'gaming',platforms:['steam'],starred:true,description:'Sample tool'},
  {slug:'example-two',name:'Example Two',category:'tools',platforms:['discord'],starred:false},
  {slug:'example-three',name:'Example Three',category:'privacy',starred:'true'},
];
const tick=()=>new Promise(r=>setImmediate(r));
async function setup(query='', platform='', data=[...apps,...tools], fail=false) {
  const ids='hub browser browser-back hub-search apps-section apps-title apps-list tools-section tool-categories hub-status view-all-apps browse-title search clear-search category saved count results browse-controls load-status'.split(' ');
  const nodes=Object.fromEntries(ids.map(id=>[id,new Element()]));
  if(platform) for(const id of ['hub','browser','browser-back','apps-section','apps-title','apps-list','tools-section','tool-categories','hub-status','view-all-apps','browse-title']) delete nodes[id];
  const location={search:query,hash:'',pathname:platform?'/'+platform+'/':'/collection/'};
  const events={};
  let calls=0;
  const document={
    body:{dataset:platform?{platform,platformName:platform}:{page:'collection'}},
    getElementById:id=>nodes[id]??null,
    createElement:()=>new Element(),
    createDocumentFragment:()=>Object.assign(new Element(),{fragment:true}),
    addEventListener(){}
  };
  const ctx={KyroCollection:model,document,location,URLSearchParams,AbortSignal,Option:class extends Element {constructor(text,value){super();this.textContent=text;this.value=value}},history:{state:null,replaceState(_,unused,url){location.search=new URL(url,'https://example.com').search}},addEventListener:(type,fn)=>events[type]=fn,fetch:async()=>{calls++;return fail && calls===1 ? {ok:false} : {ok:true,json:async()=>data}}};
  vm.runInNewContext(source,ctx);
  await tick();
  return {nodes,location,events};
}
test('hub shows four featured apps and universal Discovery',async()=>{
  const {nodes}=await setup();
  assert.deepEqual(nodes['apps-list'].children.map(x=>x.dataset.app),['steam','discord','spotify','roblox']);
  assert.equal(nodes['view-all-apps'].hidden,false);
  assert.equal(nodes['tool-categories'].children[0].href,'?browse=1&category=discovery');
});
test('all apps shows YouTube and back navigation restores hub',async()=>{
  const {nodes,location,events}=await setup('?apps=all');
  assert.equal(nodes['apps-list'].children.length,5);
  assert.equal(nodes['hub'].querySelector('h1').textContent,'All apps');
  assert.equal(nodes['browser-back'].hidden,false);
  assert.equal(nodes['tools-section'].hidden,true);
  location.search='';events.popstate();
  assert.equal(nodes['hub'].querySelector('h1').textContent,'Collection');
  assert.equal(nodes['apps-list'].children.length,4);
  assert.equal(nodes['hub'].querySelector('.hub-search').hidden,false);
  assert.equal(nodes['tools-section'].hidden,false);
});
test('Discovery includes all tool categories and reflects the URL',async()=>{
  const {nodes}=await setup('?browse=1&category=discovery');
  assert.equal(nodes['browse-title'].textContent,'Discovery');
  assert.equal(nodes['category'].value,'discovery');
  assert.equal(nodes.results.children.length,3);
  assert.equal(nodes.count.textContent,'3 tools');
});
test('Starred toggle filters only curated picks and exposes selected state',async()=>{
  const {nodes,location}=await setup('?browse=1&view=starred');
  assert.equal(nodes.results.children.length,2);
  assert.equal(nodes.saved.attrs['aria-pressed'],'true');
  nodes.saved.handlers.click();
  assert.equal(nodes.results.children.length,3);
  assert.equal(nodes.saved.attrs['aria-pressed'],'false');
  assert.ok(!location.search.includes('view='));
});
test('app collection shows only tools associated with its app',async()=>{
  const {nodes}=await setup('','steam');
  assert.equal(nodes.results.children.length,1);
  assert.equal(nodes.results.children[0].children[0].href,'../example-one/');
});
test('load error retry returns populated results',async()=>{
  const {nodes}=await setup('?browse=1','',[...apps,...tools],true);
  assert.equal(nodes.results.children[0].children[0].textContent,'Could not load the collection.');
  nodes.results.children[0].children[1].handlers.click();
  await tick();
  assert.equal(nodes.results.children.length,3);
});
test('broken app symbol falls back to the existing category glyph',async()=>{
  const {nodes}=await setup();
  const mark=nodes['apps-list'].children[0].children[0];
  mark.children[0].handlers.error();
  assert.equal(mark.children[0].className,'category-icon');
});
test('unavailable app is not shown as empty',async()=>{
  const data=[...apps.map(a=>a.slug==='steam'?{...a,unavailable:true}:a),...tools.filter(x=>!x.platforms?.includes('steam'))];
  const {nodes}=await setup('','steam',data);
  assert.equal(nodes.results.children[0].children[0].textContent,'This collection is temporarily unavailable.');
});

test('scoped sections and custom icons render from safe JSON fixtures',async()=>{
  const fixtures=[...apps,
    {slug:'sample-editor',name:'Sample Editor',category:'gaming',subcategory:'Editors',icon:'2'},
    {slug:'sample-library',name:'Sample Library',category:'gaming',subcategory:'Libraries',icon:'1'},
    {slug:'misc',name:'Misc',category:'gaming'}
  ];
  const {nodes}=await setup('?browse=1&category=gaming','',fixtures);
  assert.deepEqual(nodes.results.children.filter(el=>el.className==='tool-group-heading').map(el=>el.textContent),['Editors','Libraries','Other']);
  const cards=nodes.results.children.filter(el=>el.className==='entry');
  assert.equal(cards.length,3);
  assert.match(cards[0].children[0].children[0].innerHTML,/icons\.svg#i2/);
  nodes.search.handlers.input({target:{value:'sample'}});
  assert.equal(nodes.results.children.filter(el=>el.className==='tool-group-heading').length,0);
  assert.equal(nodes.results.children.length,2);
});
