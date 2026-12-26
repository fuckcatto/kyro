const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict')
const source=fs.readFileSync('app.js','utf8')
const code=source.slice(source.indexOf('function filtered()'),source.indexOf('let updateLibrary'))
const games=[{id:'10',name:'Alpha',last:2},{id:'20',name:'Beta',last:4}]
const ctx={state:{games,wishlist:['10'],metadata:{10:{rating:50},20:{rating:80}}},achievements:g=>g.id==='10'?[{unlocked:false}]:null,search:'',sort:'name',filter:'all',maxHours:''}
function check(values,ids){
 Object.assign(ctx,values)
 assert.deepEqual(Array.from(vm.runInNewContext(code+';filtered()',ctx),g=>g.id),ids)
}
check({filter:'one'},['10'])
check({filter:'shortlist'},['10'])
check({filter:'all',search:' 20 '},['20'])
check({search:'',sort:'last'},['20','10'])
check({sort:'review'},['20','10'])
