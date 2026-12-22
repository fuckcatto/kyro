import { test } from 'node:test';
import assert from 'node:assert/strict';
import { COMMANDS, RESPONSES, validateCatalog, createCatalog, searchCatalog, respond, installKyro } from './index.mjs';
const sample = [
  {slug:'alpha',name:'Alpha Tools',category:'software'},
  {slug:'beta',name:'Beta Library',category:'discovery'},
  {slug:'gamma',name:'Gamma Tools',category:'software'},
];
test('eight unique commands, no legacy commands', () => {
  assert.deepEqual(COMMANDS.map(x=>x.name), ['kyro','collection','community','search','random','categories','help','ping']);
  assert.equal(new Set(COMMANDS.map(x=>x.name)).size,8);
  assert.ok(Object.values(RESPONSES).every(x=>x.startsWith('https://')));
});
test('search ranks exact and multi-token results; no false matches', () => {
  assert.equal(searchCatalog(sample,'  ALPHA tools ')[0].slug,'alpha');
  assert.deepEqual(searchCatalog(sample,'software tools').map(x=>x.slug),['alpha','gamma']);
  assert.deepEqual(searchCatalog(sample,'unknown'),[]);
  assert.match(respond('search',{query:'beta'},sample),/kyro\.rip\/beta\//);
});
test('random optional category, categories counts, help and ping', () => {
  assert.match(respond('random',{category:'software'},sample,-1,()=>0.9),/gamma/);
  assert.match(respond('random',{category:'unknown'},sample),/No resources/);
  assert.match(respond('categories',{},sample),/software · 2/);
  assert.match(respond('help'),/\/search/);
  assert.match(respond('ping',{},sample,42),/42 ms/);
  assert.equal(respond('pip'),null);
});
test('reject invalid catalog slugs and duplicate entries; strip mention formatting', () => {
  assert.throws(()=>validateCatalog([{slug:'../bad',name:'Unsafe',category:'x'}]));
  assert.throws(()=>validateCatalog([sample[0],sample[0]]));
  assert.equal(validateCatalog([{slug:'x',name:'@everyone **test**',category:'hello'}])[0].name,'everyone test');
});
test('refresh cache and keep last-good catalog on failure', async () => {
  let time=0,calls=0;
  const c=createCatalog({seed:[],ttl:10,clock:()=>time,fetcher:async ()=>{calls++;if(calls>1)throw Error('offline');return {ok:true,json:async()=>sample};}});
  await Promise.all([c.refresh(),c.refresh()]);
  assert.equal(calls,1);
  assert.equal(c.get().length,3);
  await c.refresh();
  assert.equal(calls,1);
  time=20; await c.refresh(); assert.equal(calls,2); assert.equal(c.get().length,3);
});
test('replace global commands, preserve private response, ignore old command', async () => {
  const handlers={}; let registered,presence;
  const client={once(e,fn){handlers[e]=fn;},on(e,fn){handlers[e]=fn;},application:{commands:{async set(data){registered=data;}}},user:{setPresence(data){presence=data;}},ws:{ping:42}};
  installKyro(client,'clientReady',{get:()=>sample,refresh:async()=>sample});
  await handlers.clientReady();
  assert.deepEqual(registered,COMMANDS); assert.equal(presence.activities[0].name,'kyro.rip');
  const responses=[];
  for(const name of ['search','ping','pip','constructor']){
    await handlers.interactionCreate({isChatInputCommand:()=>true,commandName:name,options:{getString:k=>k==='query'?'alpha':null},reply:async data=>responses.push(data)});
  }
  assert.equal(responses.length,2); assert.match(responses[0].content,/alpha/); assert.ok(responses.every(r=>r.flags===64&&r.allowedMentions.parse.length===0));
});

test('catalog output stays under Discord message limits', () => {
  const large=Array.from({length:30},(_,i)=>({slug:'entry-'+i,name:'Resource '+i,category:('category '+i+' ').padEnd(100,'x')}));
  assert.ok(respond('categories',{},large).length < 2000);
  assert.throws(()=>validateCatalog([{slug:'x',name:'***',category:'hello'}]));
});
