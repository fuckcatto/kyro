// Additive free sign-in routes. Call before the existing paid OAuth router.
const origin='https://formline-beta.formline-app-d6e2.workers.dev';
const callback=origin+'/auth/discord/callback';
const client='1573885202671996939';
const enc=new TextEncoder(), hex=b=>Array.from(new Uint8Array(b),n=>n.toString(16).padStart(2,'0')).join('');
const random=()=>hex(crypto.getRandomValues(new Uint8Array(32))), hash=async s=>hex(await crypto.subtle.digest('SHA-256',enc.encode(s)));
const valid=s=>typeof s==='string'&&/^[a-f0-9]{64}$/.test(s), now=()=>Math.floor(Date.now()/1000);
const json=(x,status=200)=>Response.json(x,{status,headers:{'Cache-Control':'no-store','Referrer-Policy':'no-referrer'}});
const page=(text,status=200)=>new Response('<!doctype html><meta charset="utf-8"><title>Formline — Steam</title><style>body{font:16px system-ui;background:#171719;color:#eee;margin:15vh auto;max-width:450px;padding:24px}</style><h1>formline.</h1><p>'+text+'</p>',{status,headers:{'Content-Type':'text/html; charset=utf-8','Cache-Control':'no-store','Referrer-Policy':'no-referrer','Content-Security-Policy':"default-src 'none'; style-src 'unsafe-inline'"}});
export async function steamAuthRoute(request,env){
 const u=new URL(request.url), p=u.pathname, state=u.searchParams.get('state')||'';
 const isCallback=p==='/auth/discord/callback'&&state.startsWith('steam-');
 if(!isCallback&&!p.startsWith('/steam/auth/')&&!p.startsWith('/steam/community/')&&!p.startsWith('/steam/share/'))return null;
 const q=(s,...v)=>env.DB.prepare(s).bind(...v), one=(s,...v)=>q(s,...v).first(), run=(s,...v)=>q(s,...v).run();
 try{
  if(isCallback&&request.method==='GET'){
   if(!valid(state.slice(6)))return page('Invalid sign-in. Return to Formline.',400);
   const code=u.searchParams.get('code');
   const row=await one("UPDATE steam_free_pairs SET status='processing' WHERE state_hash=? AND status='pending' AND expires>? RETURNING pair_id",await hash(state),now());
   if(!row)return page('Sign-in expired. Return to Formline.',400);
   try{
    if(!code||!env.DISCORD_CLIENT_SECRET)throw Error('Authorization unavailable');
    const grant=await fetch('https://discord.com/api/v10/oauth2/token',{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded'},body:new URLSearchParams({client_id:client,client_secret:env.DISCORD_CLIENT_SECRET,grant_type:'authorization_code',code,redirect_uri:callback}),redirect:'error',signal:AbortSignal.timeout(12000)});
    if(!grant.ok)throw Error('OAuth exchange failed');const token=(await grant.json()).access_token;
    const me=await fetch('https://discord.com/api/v10/users/@me',{headers:{Authorization:'Bearer '+token},redirect:'error',signal:AbortSignal.timeout(12000)});
    if(!me.ok)throw Error('Identity unavailable');const user=await me.json();if(!/^\d{17,20}$/.test(user.id)||!user.username)throw Error('Invalid identity');
    const profile=JSON.stringify({id:user.id,username:user.username,global_name:user.global_name,avatar:user.avatar});
    const done=await one("UPDATE steam_free_pairs SET status='connected',user_json=? WHERE pair_id=? AND status='processing' AND expires>? RETURNING pair_id",profile,row.pair_id,now());
    return done?page('Discord connected. You can return to Formline — Steam.'):page('Sign-in expired. Return to Formline.',400);
   }catch{await run("UPDATE steam_free_pairs SET status='failed' WHERE pair_id=?",row.pair_id);return page('Connection failed. Return to Formline and try again.',400)}
  }
  if(p.startsWith('/steam/share/')&&request.method==='GET'){
   const id=p.slice('/steam/share/'.length);if(!valid(id))return page('Recap not found.',404);
   const share=await one('SELECT stats_json FROM steam_free_shares WHERE id=? AND expires>?',id,now());if(!share)return page('Recap expired or not found.',404);
   const stats=JSON.parse(share.stats_json);const values=['games','hours','completed','achievements'];if(!values.every(k=>Number.isSafeInteger(stats[k])&&stats[k]>=0&&stats[k]<=10000000))return page('Invalid recap.',400);
   const labels=['Games','Known playtime (hours)','Completed games','Unlocked achievements'];
   const cards=values.map((k,i)=>'<div><small>'+labels[i]+'</small><strong>'+stats[k].toLocaleString('en-US')+'</strong></div>').join('');
   let download='';try{const url=new URL(env.FORMLINE_STEAM_DOWNLOAD_URL);if(url.protocol==='https:'&&!url.username&&!url.password)download=url.href.replaceAll('&','&amp;').replaceAll('"','&quot;').replaceAll('<','&lt;').replaceAll('>','&gt;')}catch{}
   return new Response('<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Formline gaming recap</title><style>body{font:16px system-ui;background:#111113;color:#eee;margin:0;padding:32px}main{max-width:650px;margin:auto}h1{font-size:40px;letter-spacing:-2px}section{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}section div{padding:18px;border:1px solid #363638;border-radius:12px}small{color:#aaa}strong{display:block;font-size:28px;margin-top:6px}a{display:inline-block;padding:12px;background:#eee;color:#111;border-radius:8px;text-decoration:none}</style><main><p>formline. / steam</p><h1>Gaming recap.</h1><section>'+cards+'</section><p>Anonymous, user-shared snapshot. Not independently verified.</p>'+(download?'<a href="'+download+'">Download Formline</a>':'')+'</main>',{headers:{'Content-Type':'text/html; charset=utf-8','Cache-Control':'no-store','Referrer-Policy':'no-referrer','Content-Security-Policy':"default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'"}});
  }
  if(request.method!=='POST')return json({error:'Method not allowed'},405);
  const raw=await request.text();if(raw.length>4096)return json({error:'Invalid request'},413);const d=JSON.parse(raw||'{}');
  if(p==='/steam/auth/begin'){
   const pair=random(),key=random(),oauthState='steam-'+random();
   await run('DELETE FROM steam_free_pairs WHERE expires<=?',now());
   const count=await one('SELECT COUNT(*) AS n FROM steam_free_pairs');if(count.n>=5000)return json({error:'Sign-in busy'},429);
   await run("INSERT INTO steam_free_pairs(pair_id,key_hash,state_hash,status,expires) VALUES(?,?,?,'pending',?)",pair,await hash(key),await hash(oauthState),now()+600);
   return json({pair,key,url:'https://discord.com/oauth2/authorize?'+new URLSearchParams({client_id:client,response_type:'code',redirect_uri:callback,scope:'identify',state:oauthState})});
  }
  if(p==='/steam/community/revoke'){
   if(valid(d.session))await run('DELETE FROM steam_free_sessions WHERE token_hash=?',await hash(d.session));return json({ok:true});
  }
  if(p==='/steam/community/share'||p==='/steam/community/delete-share'){
   if(!valid(d.session))return json({error:'Connect Discord again'},401);
   const user=await one('SELECT user_id FROM steam_free_sessions WHERE token_hash=? AND expires>?',await hash(d.session),now());if(!user)return json({error:'Connect Discord again'},401);
   if(p.endsWith('/delete-share')){if(!valid(d.id))return json({error:'Invalid share'},400);await run('DELETE FROM steam_free_shares WHERE id=? AND user_id=?',d.id,user.user_id);return json({ok:true})}
   const stats={};for(const k of ['games','hours','completed','achievements']){const n=d.stats?.[k];if(!Number.isSafeInteger(n)||n<0||n>10000000)return json({error:'Invalid statistics'},400);stats[k]=n}
   await run('DELETE FROM steam_free_shares WHERE expires<=?',now());const count=await one('SELECT COUNT(*) AS n FROM steam_free_shares WHERE user_id=?',user.user_id);if(count.n>=20)return json({error:'Delete an existing share first'},429);
   const id=random();await run('INSERT INTO steam_free_shares(id,user_id,stats_json,expires) VALUES(?,?,?,?)',id,user.user_id,JSON.stringify(stats),now()+30*86400);return json({id,url:origin+'/steam/share/'+id});
  }
  if(!valid(d.pair)||!valid(d.key))return json({status:'expired'});
  const keyHash=await hash(d.key);
  if(p==='/steam/auth/cancel'){await run('DELETE FROM steam_free_pairs WHERE pair_id=? AND key_hash=?',d.pair,keyHash);return json({ok:true})}
  if(p==='/steam/auth/poll'){
   const row=await one('SELECT status,user_json FROM steam_free_pairs WHERE pair_id=? AND key_hash=? AND expires>?',d.pair,keyHash,now());if(!row)return json({status:'expired'});
   if(row.status!=='connected')return json({status:row.status});
   const claimed=await one("DELETE FROM steam_free_pairs WHERE pair_id=? AND key_hash=? AND status='connected' AND expires>? RETURNING user_json",d.pair,keyHash,now());if(!claimed)return json({status:'expired'});
   const user=JSON.parse(claimed.user_json),session=random();await run('DELETE FROM steam_free_sessions WHERE expires<=?',now());await run('INSERT INTO steam_free_sessions(token_hash,user_id,expires) VALUES(?,?,?)',await hash(session),user.id,now()+86400);return json({status:'connected',user,session});
  }
  return json({error:'Not found'},404);
 }catch{return json({error:'Free sign-in service unavailable'},503)}
}
