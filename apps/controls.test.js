// Offline interaction tests with a minimal DOM. Real Chrome layout is covered by smoke.py.
const vm=require('node:vm'),fs=require('node:fs'),assert=require('node:assert/strict');
class Element{
 constructor(tag){this.tag=tag;this.children=[];this.dataset={};this.style={};this.classList={add(){},remove(){}}}
 append(...items){this.children.push(...items)}
 replaceChildren(...items){this.children=items}
 get lastChild(){return this.children.at(-1)}
 insertBefore(el,before){this.children.splice(this.children.indexOf(before),0,el)}
 setAttribute(k,v){this[k]=v}
 all(){return [this,...this.children.flatMap(x=>x instanceof Element?x.all():[])]}
 querySelectorAll(){return this.all().filter(x=>x.type==='checkbox'&&!x.checked)}
}
const els={},calls=[]
const initial={games:[{name:'Sample',id:'42',installed:true,minutes:120}],connection:{steamId:'123'},components:{PIL:'failed'},settings:{},metadata:{},completionTimes:{},ratings:{},wishlist:[],sessions:[],history:[],shareLinks:[],achievements:{42:[{name:'Secret',hidden:true,id:'a',unlocked:false},{name:'Done',id:'b',unlocked:true}]}}
const ctx=vm.createContext({document:{getElementById:id=>els[id]??=new Element(id),querySelector:()=>new Element('main'),createElement:t=>new Element(t),createElementNS:(_,t)=>new Element(t),addEventListener(){}},Option:Element,URL,window:{addEventListener(){},scrollTo(){},confirm:()=>true},localStorage:{getItem:()=>null},setInterval(){},setTimeout(){},clearTimeout(){},fetch:async(path,opts)=>{calls.push([path,JSON.parse(opts.body)]);return {ok:true,json:async()=>path==='/api/state'?initial:{achievements:initial.achievements[42],failed:[],confirmed:1,requested:1}}}})
const run=s=>vm.runInContext(s,ctx)
for(const file of ['extra.js','app.js'])run(fs.readFileSync(file,'utf8'))
setImmediate(async()=>{
 assert.deepEqual(Array.from(run('Object.keys(pages)')),['overview','library','achievements','statistics','settings']);
 for(const page of run('Object.keys(pages)'))run('nav('+JSON.stringify(page)+')')
 run("selected='42';achievementStatus.set('42',{ready:true});nav('game')")
 const find=t=>els.content.all().find(x=>x.textContent===t)
 assert.equal(find('Secret'),undefined)
 await find('Select visible').onclick()
 assert(find('2 selected'))
 const search=els.content.all().find(x=>x.type==='search')
 search.value='hidden';search.oninput()
 assert(find('0 selected'))
 await find('Select visible').onclick()
 assert(find('1 selected'))
 await find('Unlock 1').onclick()
 const edit=calls.find(x=>x[0]==='/api/achievement-write')
 assert.deepEqual(edit[1],{id:'42',ids:['a'],account:'123',confirmed:true,target:true})
 await els.account.onclick();assert(calls.some(x=>x[0]==='/api/join-discord'));
 run("browse('shortlist')");assert.equal(run('filter'),'shortlist');
 console.log('Navigation, spoiler protection, selections and account confirmation passed')
})
