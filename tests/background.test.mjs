import { test } from 'node:test';
import assert from 'node:assert/strict';
import vm from 'node:vm';
import fs from 'node:fs';
const code=fs.readFileSync('background.js','utf8');
function simulate({saved=null,referrer='',nav='navigate',reduced=false,now=100000,random=[.1,.8]}={}){
  const wave={style:{}},trail={style:{}};
  const bg={querySelector:s=>s==='.wave'?wave:s==='.wave-trail'?trail:null},events={},frames=new Map();let next=0,clock=now,ri=0,db=saved;
  const mq={matches:reduced,addEventListener(n,f){events['media:'+n]=f;}};
  const document={referrer,hidden:false,querySelector:()=>bg,addEventListener(n,f){events[n]=f;}};
  vm.runInNewContext(code,{document,location:{origin:'https://kyro.rip'},URL,Date:{now:()=>clock},Math:Object.assign(Object.create(Math),{random:()=>random[ri++%random.length]}),performance:{getEntriesByType:()=>[{type:nav}]},sessionStorage:{getItem(){return db;},setItem(k,v){db=v;}},matchMedia:()=>mq,requestAnimationFrame(f){frames.set(++next,f);return next;},cancelAnimationFrame(id){frames.delete(id);},addEventListener(n,f){events[n]=f;}});
  return {wave,trail,document,mq,events,frames,stored:()=>db,advance(ms){clock+=ms;const current=[...frames.values()];frames.clear();current.forEach(f=>f(clock));}};
}
test('independent gradient layers move smoothly over time',()=>{const s=simulate();const before=s.wave.style.transform, d=s.trail.style.transform;s.advance(2500);assert.notEqual(s.wave.style.transform,before);assert.notEqual(s.trail.style.transform,d);});
test('internal navigation shares the exact phase at the same instant',()=>{const a=simulate();a.advance(4000);const b=simulate({saved:a.stored(),referrer:'https://kyro.rip/collection/',now:104000,random:[.7,.2]});assert.equal(b.stored(),a.stored());assert.equal(b.wave.style.transform,a.wave.style.transform);assert.equal(b.trail.style.transform,a.trail.style.transform);});
test('new outside entry gets a fresh seed',()=>{const a=simulate();const b=simulate({saved:a.stored(),referrer:'https://example.org',random:[.7,.2]});assert.notEqual(b.stored(),a.stored());assert.notEqual(b.wave.style.transform,a.wave.style.transform);});
test('reduced motion remains static, including live preference change',()=>{const s=simulate({reduced:true});assert.equal(s.wave.style.transform,'');assert.equal(s.frames.size,0);assert.equal(s.trail.style.transform,'');s.mq.matches=false;s.events['media:change']();assert.equal(s.frames.size,1);s.mq.matches=true;s.events['media:change']();assert.equal(s.frames.size,0);assert.equal(s.wave.style.transform,'');});
test('hidden pages and pagehide stop requesting frames',()=>{const s=simulate();s.document.hidden=true;s.events.visibilitychange();assert.equal(s.frames.size,0);s.document.hidden=false;s.events.visibilitychange();assert.equal(s.frames.size,1);s.events.pagehide();assert.equal(s.frames.size,0);});

test('background gradients are viewport-sized CSS without the old SVG filter',()=>{const css=fs.readFileSync('assets/site.css','utf8');assert.match(css,/\.bg\{position:fixed;inset:0/);assert.match(css,/radial-gradient\(ellipse/);for(const p of ['index.html','404.html','collection/index.html','scripts/platform-template.html','scripts/resource-template.html']){const html=fs.readFileSync(p,'utf8');assert.match(html,/class="bg"/);assert.doesNotMatch(html,/feGaussianBlur/);assert.match(html,/class="wave-trail"/);}});
