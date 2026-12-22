import { createServer } from 'node:http';
import { pathToFileURL } from 'node:url';
export const categories = ['gaming','entertainment','software','privacy','discovery'];
export const resources = [
 {slug:'itch-io',name:'itch.io',category:'gaming',url:'https://itch.io/',description:'Independent games and creator storefronts.'},
 {slug:'libreoffice',name:'LibreOffice',category:'software',url:'https://www.libreoffice.org/',description:'Open-source office suite.'},
 {slug:'project-gutenberg',name:'Project Gutenberg',category:'discovery',url:'https://www.gutenberg.org/',description:'Public-domain ebooks, subject to local copyright rules.'},
 {slug:'eff',name:'Electronic Frontier Foundation',category:'privacy',url:'https://www.eff.org/',description:'Digital rights and privacy education.'},
 {slug:'pbs',name:'PBS',category:'entertainment',url:'https://www.pbs.org/',description:'Public broadcasting and educational programming.'}
];
export function handler(req,res){
 const send=(status,data)=>{res.writeHead(status,{'Content-Type':'application/json; charset=utf-8','X-Content-Type-Options':'nosniff','Cache-Control':'no-store'});res.end(JSON.stringify(data));};
 if(req.method!=='GET') {res.setHeader('Allow','GET');return send(405,{error:'Method not allowed'});}
 let u;try{u=new URL(req.url,'http://localhost');}catch{return send(400,{error:'Invalid URL'});}
 if(u.pathname==='/api/categories')return send(200,{categories});
 if(u.pathname==='/api/resources'){
 const q=(u.searchParams.get('q')??'').trim().toLowerCase(), category=u.searchParams.get('category');
 const limit=Number(u.searchParams.get('limit')??20),offset=Number(u.searchParams.get('offset')??0);
 if(q.length>200||(category&&!categories.includes(category))||!Number.isSafeInteger(limit)||limit<1||limit>100||!Number.isSafeInteger(offset)||offset<0)return send(400,{error:'Invalid filter or pagination'});
 const matches=resources.filter(r=>(!category||r.category===category)&&`${r.name} ${r.description}`.toLowerCase().includes(q));
 return send(200,{items:matches.slice(offset,offset+limit),total:matches.length,limit,offset});
 }
 const match=/^\/api\/resources\/([a-z0-9-]+)$/.exec(u.pathname);
 if(match){const item=resources.find(r=>r.slug===match[1]);return item?send(200,item):send(404,{error:'Not found'});}
 return send(404,{error:'Not found'});
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href)createServer(handler).listen(Number(process.env.PORT??8787),'127.0.0.1');
