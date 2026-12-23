// In-memory KV and mocked Telegram only. The real Worker routes every request.
import worker from '../cloudflare-worker/worker.js'
import {createInterface} from 'node:readline'
import {createHash} from 'node:crypto'
const values=new Map()
const messages=[]
let uploads=0, hash=''
const env={TELEGRAM_WEBHOOK_SECRET:'fixture',ALLOWED_CHAT_ID:'123',TELEGRAM_BOT_TOKEN:'fixture',
 WINDOWS_ONLY:'true',PROMPT_CONTEXT_KV:{
 get:async k=>values.get(k)??null,put:async(k,v)=>values.set(k,v),delete:async k=>values.delete(k),
 list:async({prefix})=>({keys:[...values.keys()].filter(k=>k.startsWith(prefix)).map(name=>({name}))})}}
globalThis.fetch=async(url,init)=>{
 if(String(url).endsWith('/sendDocument')){
  uploads++
  const bytes=await init.body.get('document').arrayBuffer()
  hash=createHash('sha256').update(new Uint8Array(bytes)).digest('hex')
  return Response.json({ok:true,result:uploads===1?{}:{chat:{id:123},document:{file_id:'fixture'}}})
 }
 if(!String(url).endsWith('/sendMessage'))throw Error('Unexpected endpoint')
 messages.push(JSON.parse(init.body).text)
 return Response.json({ok:true})
}
const send=(text,id)=>worker.fetch(new Request('https://worker.invalid/webhook',{method:'POST',
 headers:{'X-Telegram-Bot-Api-Secret-Token':'fixture','Content-Type':'application/json'},
 body:JSON.stringify({message:{text,chat:{id:123,type:'private'},from:{id:123}},update_id:id})}),env)
await send('/pairwindows',1)
const token=messages.pop().split('#')[1]
const paired=await worker.fetch(new Request('https://worker.invalid/studio/pair',{method:'POST',headers:{Authorization:'Bearer '+token}}),env)
const {key}=await paired.json()
await send('/film next click',2)
await send('/film next click',2)
console.log(JSON.stringify({key,queued:messages.length}))
for await(const line of createInterface({input:process.stdin})){
 const {url,headers,data}=JSON.parse(line)
 if(url==='status'){
  await send('/status',3)
  console.log(JSON.stringify({message:messages.pop(),uploads,hash}))
  continue
 }
 const body=Buffer.from(data,'base64')
 headers['Content-Length']=String(body.length)
 const response=await worker.fetch(new Request(url,{method:'POST',headers,body}),env)
 console.log(JSON.stringify({status:response.status,text:await response.text()}))
}
