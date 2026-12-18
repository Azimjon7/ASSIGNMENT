const stamp=()=>new Date(Date.now()+18000000).toISOString().replace('Z','+05:00');
function send(body,status=200,cookie=''){
  const json=typeof body!=='string';
  const headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Content-Type':(json?'application/json':'text/html')+'; charset=utf-8','Referrer-Policy':'no-referrer'};
  if(cookie) headers['Set-Cookie']='ps_trial='+cookie+'; HttpOnly; Secure; Path=/; SameSite=Lax; Max-Age=2592000';
  return new Response(json?JSON.stringify(body):body,{headers,status});
}
async function stats(db,json){
 const counts='COUNT(DISTINCT visitor) AS browsers, COUNT(*) AS predictions, COUNT(label_time) AS feedback';
 const total=await db.prepare('SELECT '+counts+' FROM events').first();
 const rows=(await db.prepare('SELECT substr(at,1,10) AS day, '+counts+' FROM events GROUP BY day ORDER BY day DESC LIMIT 30').all()).results;
 if(json)return send({total,days:rows,timezone:'Asia/Tashkent'});
 const tr=r=>'<tr><td>'+r.day+'</td><td>'+r.browsers+'</td><td>'+r.predictions+'</td><td>'+r.feedback+'</td></tr>';
 return send(`<!doctype html><html lang="uz"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>PayScope · Sinov</title>
 <style>body{font:16px/1.55 system-ui,sans-serif;color:#132443;background:#f2f5f9;margin:6vh auto;padding:0 16px;max-width:760px}a{color:#1556c4}h1{letter-spacing:-1px;font-size:clamp(26px,5vw,38px)}section{background:#102957;color:white;padding:24px;border-radius:18px}strong{font-size:48px;line-height:1.2}table{background:white;border-collapse:collapse;width:100%;font-size:clamp(12px,3vw,16px)}td,th{padding:10px 4px;text-align:right;border-bottom:1px solid #dbe2ec}td:first-child,th:first-child{text-align:left}p{color:#465570}progress{width:100%;accent-color:#60dcad;height:16px}</style>
 <a href="/">← PayScope</a><h1>Sinov natijalari</h1>
 <section><strong>${total.browsers}</strong> ta faol brauzer <progress value="${Math.min(10,total.browsers)}" max="10"></progress>Jami ${total.predictions} ta prognoz va ${total.feedback} ta tasdiqlangan ma’lumot</section>
 <p>Maqsad 10 kishiga sinatish. Faqat prognoz olgan brauzerlar sanaladi. Bir brauzerdan bir necha marta foydalanish umumiy brauzerlar sonini oshirmaydi. Bir odam bir nechta qurilmada kirishi mumkin. Ishtirokchilar sonini alohida tasdiqlang.</p>
 <h2>Kunlik faollik</h2><table><thead><tr><th>Sana</th><th>Brauzer</th><th>Prognoz</th><th>Javob</th></tr></thead><tbody>${rows.map(tr).join('')||'<tr><td colspan="4">Hali prognoz olinmagan.</td></tr>'}</tbody></table>
 <p>Toshkent vaqti bo‘yicha oxirgi 30 faol kun. Kunlik hisobga bir brauzer turli kunlarda qayta kirishi mumkin.</p>
 <a href="/stats">Yangilash</a> &nbsp; <a href="/api/stats">JSON ma’lumotlar</a></html>`);
}
const pagesOrigin='https://azimjon7.github.io';
export default {async fetch(request,env){
 const pages=request.headers.get('Origin')===pagesOrigin;
 const response=await processRequest(request,env,pages);
 if(pages){
   response.headers.set('Access-Control-Allow-Origin',pagesOrigin);
   response.headers.set('Vary','Origin');
 }
 return response;
}};
async function processRequest(request,env,pages){
 const u=new URL(request.url),p=u.pathname;
 if(request.method==='GET' && (p==='/stats'||p==='/api/stats'))return stats(env.DB,p==='/api/stats');
 const cookieId=(request.headers.get('Cookie')||'').match(/(?:^|;\s*)ps_trial=([0-9a-f-]{36})(?:$|;)/)?.[1];
 if(request.method==='GET'&&p==='/')return send(PAGE,200,cookieId?'':crypto.randomUUID());
 if(!['/predict','/label'].includes(p))return send({error:'Not found'},404);
 if(request.method!=='POST')return send({error:'Use POST'},405);
 if(pages ? !request.headers.get('Content-Type')?.startsWith('text/plain') : (request.headers.get('Origin')!==u.origin || !request.headers.get('Content-Type')?.startsWith('application/json')))return send({error:'Use the form'},403);
 if(Number(request.headers.get('Content-Length'))>12000)return send({error:'Too large'},413);
 const body=await request.json().catch(()=>null);
 if(!body)return send({error:'Invalid JSON'},400);
 if(pages&&!/^[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}$/.test(body.visitor))return send({error:'Missing browser ID'},400);
 const old=pages?body.visitor:cookieId;
 if(p==='/predict'){
  if(typeof body.text!=='string'||body.text.length>1600)return send({error:'Invalid title'},400);
  let r;try{r=infer(body.text.trim())}catch{return send({error:'Unsupported role'},400)}
  const visitor=old||crypto.randomUUID();
  r.id=crypto.randomUUID();r.time=stamp();
  await env.DB.prepare('INSERT INTO events (id,visitor,at,family,level,confidence,pay,version) VALUES (?,?,?,?,?,?,?,?)').bind(r.id,visitor,r.time,r.family,r.level,r.confidence,r.pay,r.version).run();
  return send(r,200,old?'':visitor);
 }
 const {id,level,pay}=body;
 if(!old||typeof id!=='string'||(!level&&pay===null)||!['',...D.classes].includes(level)||(pay!==null&&!(Number.isFinite(pay)&&pay>=0.5&&pay<=150)))return send({error:'Check feedback'},400);
 const result=await env.DB.prepare('UPDATE events SET label_level=?,label_salary=?,label_time=? WHERE id=? AND visitor=? AND label_time IS NULL').bind(level||null,pay,stamp(),id,old).run();
 return result.meta.changes===1?send({saved:true}):send({error:'Unknown or already labelled'},409);
}
