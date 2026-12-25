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
  const id = sourceId.startsWith('telegram-') ? sourceId : await hash(sourceId);
  if (await kv.get('ifx:event:'+id)) return ok();
  if (!message || message.length>1800) {
    await send('Use /ifx followed by a Tradebook risk brief, or /film followed by a finance explainer. Maximum 1800 characters.');
    return ok();
  }
  if (sourceId.startsWith('telegram-')) {
    await kv.put('job:'+id,JSON.stringify({request_id:id,chat_id:env.ALLOWED_CHAT_ID,stage:'queued',
      updated_at:new Date().toISOString()}),{expirationTtl:week});
    await kv.put('ifx:last-cloud',id,{expirationTtl:week});
  }
  const result=await fetch('https://api.github.com/repos/'+env.GITHUB_REPO+'/dispatches',{
    method:'POST',
    headers:{'Content-Type':'application/json',Authorization:'Bearer '+env.GITHUB_PAT,
      Accept:'application/vnd.github+json','User-Agent':'IFX-Film'},
    body:JSON.stringify({event_type:'ifx_film',client_payload:{text:message,request_id:id}})
  });
  if (!result.ok) {
    if (!sourceId.startsWith('telegram-')) return new Response('Dispatch failed',{status:502});
    await kv.put('job:'+id,JSON.stringify({request_id:id,stage:'dispatch failed'}),{expirationTtl:week});
    await send('Cloud dispatch failed (HTTP '+result.status+'). No render started. Check GitHub access.');
    return ok();
  }
  await kv.put('ifx:event:'+id,'queued',{expirationTtl:7*86400});
  await send('IFX Trades • Cloud production queued. The finished reel will arrive here. Your PC can stay off. Use /status for progress.');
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
    await send(windowsOnly(env)?'Disconnected. Production paused. Re-pair and resend unfinished jobs.':'PC disconnected. Cloud production is still active.');
  } else {
    const token=random();
    await kv.put('ifx:pair',await hash(token),{expirationTtl:600});
    await send('Private pairing code for the Windows installer. Valid for 10 minutes. Do not share.\n'+
      new URL(request.url).origin+'#'+token);
  }
  return ok();
}

const week=7*86400;
export const windowsOnly=env=>env.WINDOWS_ONLY!=='false';
const pcPrefix=digest=>'ifx:pc:'+digest+':';

export async function windowsInbox(request,env,update,send) {
  const kv=env.PROMPT_CONTEXT_KV;
  const msg=update?.message;
  const owner=String(env.ALLOWED_CHAT_ID);
  if (!kv || !env.TELEGRAM_WEBHOOK_SECRET || !env.ALLOWED_CHAT_ID ||
      msg?.chat?.type!=='private' || String(msg.chat.id)!==owner ||
      String(msg.from?.id)!==owner || msg.from.is_bot) return deny();
  const text=msg.text?.trim() || '';
  const cloud=text.match(/^\/(?:cloud|reel)(?:@\w+)?(?:\s+|$)/i);
  if (cloud) {
    const brief=text.slice(cloud[0].length).trim();
    if (!brief || brief.length>1794) {
      await send('Send /reel plus a brief (up to 1794 characters). It uses the shared GitHub renderer and delivers the result here.');
      return ok();
    }
    return queueFilm(env,filmText('film',brief),'telegram-'+update.update_id,send);
  }
  if (/^\/(un)?pairwindows(?:@\w+)?$/i.test(text)) {
    return telegramFilm(request,env,msg,update,send);
  }
  const digest=await kv.get('ifx:device');
  const prefix=pcPrefix(digest);
  if (/^\/status(?:@\w+)?$/i.test(text)) {
    const cloudId=await kv.get('ifx:last-cloud');
    const job=cloudId && JSON.parse(await kv.get('job:'+cloudId)||'null');
    const summary=job ? 'Latest cloud reel: '+job.stage : 'No recent cloud reel';
    if (!digest) {
      await send(summary+'\n/reel works without a Windows PC.');
      return ok();
    }
    const last=await kv.get('seen:'+digest);
    const jobs=await kv.list({prefix,limit:10});
    const reports=[];
    for (const {name} of jobs.keys) {
      reports.push(name.slice(prefix.length)+' • '+(await kv.get('phase:'+name)||'queued'));
    }
    await send([summary,'Windows • Last contact '+(last||'not seen in 7 days'),
      ...reports,await kv.get('latest:'+digest)||'',reports.length?'':'No pending jobs'].filter(Boolean).join('\n'));
    return ok();
  }
  if (!digest) {
    await send('Use /reel with a brief to render in the cloud. For local /film jobs, pair Windows first.');
    return ok();
  }
  const brief=text.replace(/^\/(film|ifx|reel|video)(?:@\w+)?(?:\s+|$)/i,'').trim();
  const id=String(update.update_id);
  if (!brief || brief.startsWith('/') || brief.length>1800 || !/^\d{1,20}$/.test(id)) {
    await send('Use /reel for cloud. For Windows • Send text or a public HTTPS page, up to 1800 characters. Try voice=duet, tone=energy or cut=clock. /status checks your PC.');
    return ok();
  }
  const name=prefix+id;
  if (await kv.get(name) || await kv.get('ifx:sent:'+name)) return ok();
  await kv.put(name,JSON.stringify({id,brief}),{expirationTtl:week});
  await send('Queued for Windows • '+id+' • Waiting up to 7 days for your PC. /status');
  return ok();
}

export async function device(request,env,path) {
  const kv=env.PROMPT_CONTEXT_KV;
  const auth=request.headers.get('Authorization') || '';
  if (!kv || !env.ALLOWED_CHAT_ID || !env.TELEGRAM_BOT_TOKEN || request.method!=='POST') return deny();
  if (path==='/studio/plan') {
    if (windowsOnly(env) || !env.PIPELINE_CALLBACK_SECRET || auth!=='Bearer '+env.PIPELINE_CALLBACK_SECRET) return deny();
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
  const local=windowsOnly(env);
  const prefix=local?pcPrefix(digest):'ifx:job:'+digest+':';
  if (path==='/studio/next') {
    if (local) {
      if (request.headers.get('X-Studio-Protocol')!=='2') return new Response(null,{status:204});
      const last=await kv.get('seen:'+digest);
      if (!last || Date.now()-Date.parse(last)>300000)
        await kv.put('seen:'+digest,new Date().toISOString(),{expirationTtl:week});
    }
    const values=await kv.list({prefix,limit:8});
    for (const {name} of values.keys) {
      if (await kv.get('ifx:sent:'+name)) continue;
      const data=await kv.get(name);
      if (data) return Response.json(JSON.parse(data));
    }
    return new Response(null,{status:204});
  }
  if (local && path==='/studio/progress') {
    const id=request.headers.get('X-Job')||'';
    const phase=request.headers.get('X-Phase');
    const name=prefix+id;
    if (!/^\d{1,20}$/.test(id) || !['producing','uploading','failed'].includes(phase) || !await kv.get(name)) return deny();
    if (phase==='failed') {
      const error=(request.headers.get('X-Error')||'RendererError').replace(/[^A-Za-z0-9_.-]/g,'_').slice(0,80);
      await kv.put('latest:'+digest,id+' failed • '+error+' • Check studio.log on the PC and resend.',{expirationTtl:week});
      await kv.put('ifx:sent:'+name,'failed',{expirationTtl:week});
      await kv.delete(name);
    } else {
      await kv.put('phase:'+name,phase,{expirationTtl:3600});
    }
    return ok();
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
    data.set('caption','IFX Trades • Windows • 60 fps • '+id);
    const result=await fetch('https://api.telegram.org/bot'+env.TELEGRAM_BOT_TOKEN+'/sendDocument',{method:'POST',body:data});
    const receipt=result.ok && await result.json();
    if (!receipt?.ok || (local && (!receipt.result?.document?.file_id ||
        String(receipt.result.chat?.id)!==String(env.ALLOWED_CHAT_ID)))) return new Response('Delivery failed',{status:502});
    await kv.put('ifx:sent:'+name,'1',{expirationTtl:local?week:ttl});
    if (local) await kv.put('latest:'+digest,id+' delivered',{expirationTtl:week});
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
