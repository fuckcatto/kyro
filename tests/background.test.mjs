import { test } from 'node:test';
import assert from 'node:assert/strict';
import vm from 'node:vm';
import fs from 'node:fs';
const code=fs.readFileSync('background.js','utf8');
function simulate({saved=null,referrer='',nav='navigate',reduced=false,now=100000,random=[.1,.8]}={}){
  const el=(attrs={})=>({attrs:{...attrs},style:{},setAttribute(k,v){this.attrs[k]=String(v);},getAttribute(k){return this.attrs[k]??null;},removeAttribute(k){delete this.attrs[k];}});
  const path=el({d:'M-60 310 Q130 100 320 230 T680 120'}),ellipse=el({cx:'340',cy:'285',ry:'105'}),wave=el();
  wave.querySelector=s=>s==='path'?path:s==='ellipse'?ellipse:null;
  const bg={querySelector:()=>wave},events={},frames=new Map();let next=0,clock=now,ri=0,db=saved;
  const mq={matches:reduced,addEventListener(n,f){events['media:'+n]=f;}};
  const document={referrer,hidden:false,querySelector:()=>bg,addEventListener(n,f){events[n]=f;}};
  vm.runInNewContext(code,{document,location:{origin:'https://kyro.rip'},URL,Date:{now:()=>clock},Math:Object.assign(Object.create(Math),{random:()=>random[ri++%random.length]}),performance:{getEntriesByType:()=>[{type:nav}]},sessionStorage:{getItem(){return db;},setItem(k,v){db=v;}},matchMedia:()=>mq,requestAnimationFrame(f){frames.set(++next,f);return next;},cancelAnimationFrame(id){frames.delete(id);},addEventListener(n,f){events[n]=f;}});
  return {wave,path,ellipse,document,mq,events,frames,stored:()=>db,advance(ms){clock+=ms;const current=[...frames.values()];frames.clear();current.forEach(f=>f(clock));}};
}
test('original SVG backdrop visibly moves and deforms over time',()=>{const s=simulate();const before=s.wave.attrs.transform, d=s.path.attrs.d;s.advance(2500);assert.notEqual(s.wave.attrs.transform,before);assert.notEqual(s.path.attrs.d,d);});
test('internal navigation shares the exact phase at the same instant',()=>{const a=simulate();a.advance(4000);const b=simulate({saved:a.stored(),referrer:'https://kyro.rip/collection/',now:104000,random:[.7,.2]});assert.equal(b.stored(),a.stored());assert.equal(b.wave.attrs.transform,a.wave.attrs.transform);assert.equal(b.path.attrs.d,a.path.attrs.d);});
test('new outside entry gets a fresh seed',()=>{const a=simulate();const b=simulate({saved:a.stored(),referrer:'https://example.org',random:[.7,.2]});assert.notEqual(b.stored(),a.stored());assert.notEqual(b.wave.attrs.transform,a.wave.attrs.transform);});
test('reduced motion remains static, including live preference change',()=>{const s=simulate({reduced:true});assert.equal(s.wave.attrs.transform,undefined);assert.equal(s.frames.size,0);assert.equal(s.path.attrs.d,'M-60 310 Q130 100 320 230 T680 120');s.mq.matches=false;s.events['media:change']();assert.equal(s.frames.size,1);s.mq.matches=true;s.events['media:change']();assert.equal(s.frames.size,0);assert.equal(s.wave.attrs.transform,undefined);});
test('hidden pages and pagehide stop requesting frames',()=>{const s=simulate();s.document.hidden=true;s.events.visibilitychange();assert.equal(s.frames.size,0);s.document.hidden=false;s.events.visibilitychange();assert.equal(s.frames.size,1);s.events.pagehide();assert.equal(s.frames.size,0);});
