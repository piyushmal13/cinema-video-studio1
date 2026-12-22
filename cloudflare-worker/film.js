// Only a private owner chat can enrol a renderer. A device never gets a bot token,
// GitHub permission, general command runner, remote file path or arbitrary upload URL.
const ttl = 12 * 3600;
const encoder = new TextEncoder();
const hex = bytes => Array.from(new Uint8Array(bytes), b => b.toString(16).padStart(2, '0')).join('');
const hash = async s => hex(await crypto.subtle.digest('SHA-256', encoder.encode(s)));
const deny = () => new Response('Denied', {status:403});
const ok = () => new Response('OK');
const random = () => hex(crypto.getRandomValues(new Uint8Array(32)));

function filmText(mode, brief) {
  // Reserve the comparison for an explicit request for its known preset.
  const preset = /^tradebook(?: pro)?(?:[ ,]+(?:gold|silver|hook=(?:interrupt|question|challenge)))*$/i;
  if (!brief || (mode==='ifx' && preset.test(brief))) return brief;
  return '/film '+brief;
}

export async function queueFilm(env, message, sourceId, send) {
  const kv = env.PROMPT_CONTEXT_KV;
  if (!kv || !env.ALLOWED_CHAT_ID || !env.GITHUB_REPO || !env.GITHUB_PAT) {
    return new Response('Film service unavailable', {status:503});
  }
  const id = await hash(sourceId);
  if (await kv.get('ifx:event:'+id)) return ok();
  if (!message || message.length>1800) {
    await send('Use /ifx followed by a Tradebook risk brief, or /film followed by a finance explainer. Maximum 1800 characters.');
    return ok();
  }
  const result=await fetch('https://api.github.com/repos/'+env.GITHUB_REPO+'/dispatches',{
    method:'POST',
    headers:{'Content-Type':'application/json',Authorization:'Bearer '+env.GITHUB_PAT,
      Accept:'application/vnd.github+json','User-Agent':'IFX-Film'},
    body:JSON.stringify({event_type:'ifx_film',client_payload:{text:message,request_id:id}})
  });
  if (!result.ok) return new Response('Dispatch failed',{status:502});
  await kv.put('ifx:event:'+id,'queued',{expirationTtl:7*86400});
  await send('IFX Trades • Cloud production queued. The finished reel will arrive here. A paired PC can make an additional 60 fps master.');
  return ok();
}

export async function telegramFilm(request,env,message,update,send) {
  const text=message.text?.trim() || '';
  const match=text.match(/^\/(ifx|film|pairwindows|unpairwindows)(?:@\w+)?(?:\s+|$)/i);
  if (!match) return null;
  if (!env.TELEGRAM_WEBHOOK_SECRET || !env.ALLOWED_CHAT_ID || !env.PROMPT_CONTEXT_KV ||
      message.chat.type!=='private' || String(message.from?.id)!==String(env.ALLOWED_CHAT_ID)) return deny();
  const mode=match[1].toLowerCase();
  if (mode==='ifx'||mode==='film') {
    const brief=text.slice(match[0].length).trim();
    const body=filmText(mode,brief);
    return queueFilm(env,body,'tg:'+update.update_id,send);
  }
  const kv=env.PROMPT_CONTEXT_KV;
  if (mode==='unpairwindows') {
    await kv.delete('ifx:device');
    await kv.delete('ifx:pair');
    await send('PC disconnected. Cloud production is still active.');
  } else {
    const token=random();
    await kv.put('ifx:pair',await hash(token),{expirationTtl:600});
    await send('Private pairing code for the Windows installer. Valid for 10 minutes. Do not share.\n'+
      new URL(request.url).origin+'#'+token);
  }
  return ok();
}

export async function device(request,env,path) {
  const kv=env.PROMPT_CONTEXT_KV;
  const auth=request.headers.get('Authorization') || '';
  if (!kv || !env.ALLOWED_CHAT_ID || !env.TELEGRAM_BOT_TOKEN || request.method!=='POST') return deny();
  if (path==='/studio/plan') {
    if (!env.PIPELINE_CALLBACK_SECRET || auth!=='Bearer '+env.PIPELINE_CALLBACK_SECRET) return deny();
    const dev=await kv.get('ifx:device');
    if (!dev) return ok();
    const body=await request.text();
    if (body.length>30000) return deny();
    const {id,plan}=JSON.parse(body);
    if (!/^\d{1,24}$/.test(id) || !(plan?.kind==='custom' ? Array.isArray(plan.shots) : plan?.kind==='tradebook' && ['challenge','interrupt','question'].includes(plan.hook))) return deny();
    await kv.put('ifx:job:'+dev+':'+id,body,{expirationTtl:ttl});
    return ok();
  }
  if (!/^Bearer [a-f0-9]{64}$/.test(auth)) return deny();
  const digest=await hash(auth.slice(7));
  if (path==='/studio/pair') {
    if (digest!==await kv.get('ifx:pair')) return deny();
    const key=random();
    await kv.delete('ifx:pair');
    await kv.put('ifx:device',await hash(key));
    return Response.json({key},{headers:{'cache-control':'no-store'}});
  }
  if (digest!==await kv.get('ifx:device')) return deny();
  const prefix='ifx:job:'+digest+':';
  if (path==='/studio/next') {
    const values=await kv.list({prefix,limit:8});
    for (const {name} of values.keys) {
      if (await kv.get('ifx:sent:'+name)) continue;
      const data=await kv.get(name);
      if (data) return Response.json(JSON.parse(data));
    }
    return new Response(null,{status:204});
  }
  if (path==='/studio/result') {
    const id=request.headers.get('X-Job') || '';
    if (!/^\d{1,24}$/.test(id)) return deny();
    const name=prefix+id;
    if (await kv.get('ifx:sent:'+name)) return ok();
    if (!await kv.get(name)) return deny();
    const size=Number(request.headers.get('Content-Length'));
    if (size<100000 || size>48500000 || !Number.isInteger(size)) return deny();
    const video=await request.blob();
    if (video.size!==size || (await video.slice(4,8).text())!=='ftyp') return deny();
    const data=new FormData();
    data.set('document',video,'IFX-'+id+'.mp4');
    data.set('chat_id',String(env.ALLOWED_CHAT_ID));
    data.set('caption','Windows master • IFX Trades • 60 fps');
    const result=await fetch('https://api.telegram.org/bot'+env.TELEGRAM_BOT_TOKEN+'/sendDocument',{method:'POST',body:data});
    if (!result.ok || !(await result.json()).ok) return new Response('Delivery failed',{status:502});
    await kv.put('ifx:sent:'+name,'1',{expirationTtl:ttl});
    await kv.delete(name);
    return ok();
  }
  return deny();
}

export async function whatsapp(request,env,send) {
  if (!env.WA_VERIFY_TOKEN || !env.WA_APP_SECRET || !env.WA_OWNER || !env.WA_PHONE_ID) return deny();
  const q=new URL(request.url).searchParams;
  if (request.method==='GET') {
    return q.get('hub.mode')==='subscribe' && q.get('hub.verify_token')===env.WA_VERIFY_TOKEN ?
      new Response(q.get('hub.challenge'),{headers:{'Content-Type':'text/plain'}}) : deny();
  }
  if (request.method!=='POST') return deny();
  const sig=request.headers.get('X-Hub-Signature-256') || '';
  if (!/^sha256=[a-f0-9]{64}$/.test(sig)) return deny();
  const bytes=await request.arrayBuffer();
  const key=await crypto.subtle.importKey('raw',encoder.encode(env.WA_APP_SECRET),
    {name:'HMAC',hash:'SHA-256'},false,['verify']);
  const mac=Uint8Array.from(sig.slice(7).match(/../g),s=>parseInt(s,16));
  if (!await crypto.subtle.verify('HMAC',key,mac,bytes)) return deny();
  const body=JSON.parse(new TextDecoder().decode(bytes));
  for (const entry of body.entry||[]) for (const {value} of entry.changes||[]) {
    if (value?.metadata?.phone_number_id!==env.WA_PHONE_ID) continue;
    for (const msg of value.messages||[]) {
      if (msg.from!==env.WA_OWNER || msg.type!=='text' || !msg.id) continue;
      const raw=msg.text.body.trim();
      const brief=filmText(/^\/ifx\s+/i.test(raw)?'ifx':'film', raw.replace(/^\/(?:ifx|film)\s+/i,'').trim());
      const r=await queueFilm(env,brief,'wa:'+msg.id,send);
      if (!r.ok) return r;
    }
  }
  return ok();
}
