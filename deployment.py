"""Single-worker ASGI staging service, with bounded state and strict origin checking.
Run via uvicorn; do not claim public production approval from a staging test.
"""
import os, json, time, secrets
from pathlib import Path
from http.cookies import SimpleCookie
from urllib.parse import urlsplit
from engine import Knowledge, Session
ROOT=Path(__file__).parent
class TutorASGI:
 def __init__(self,origin=None):
  self.origin=origin or os.environ.get('ALGEBRA_ORIGIN','https://127.0.0.1:8443')
  u=urlsplit(self.origin)
  if u.scheme!='https' or not u.hostname or u.path or u.query or u.fragment or u.username or u.password:raise ValueError('Set ALGEBRA_ORIGIN to an HTTPS origin without a trailing slash')
  self.host=u.netloc.encode();self.sessions={};self.kb=Knowledge();self.window=[]
 async def __call__(self,scope,receive,send):
  if scope['type']!='http':return
  headers=dict(scope['headers']); path=scope['path']; method=scope['method']
  async def reply(code,data,mime=b'application/json',cookie=None):
   body=json.dumps(data).encode() if mime==b'application/json' else data
   h=[(b'content-type',mime),(b'content-length',str(len(body)).encode()),(b'cache-control',b'no-store'),(b'x-content-type-options',b'nosniff'),(b'x-frame-options',b'DENY'),(b'referrer-policy',b'no-referrer'),(b'content-security-policy',b"default-src 'self'; script-src 'self'; style-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"),(b'strict-transport-security',b'max-age=31536000'),(b'permissions-policy',b'camera=(), microphone=(), geolocation=()')]
   if cookie:h.append((b'set-cookie',f'__Host-as_session={cookie}; Secure; HttpOnly; SameSite=Strict; Path=/'.encode()))
   await send({'type':'http.response.start','status':code,'headers':h});await send({'type':'http.response.body','body':body})
  if headers.get(b'host')!=self.host:return await reply(403,{'error':'Host not allowed'})
  if scope.get('scheme')!='https':return await reply(403,{'error':'HTTPS required'})
  if method not in ('GET','POST'):return await reply(405,{'error':'Method not allowed'})
  if method=='POST' and headers.get(b'origin')!=self.origin.encode():return await reply(403,{'error':'Origin not allowed'})
  now=time.monotonic();self.window=[t for t in self.window if now-t<60]
  if len(self.window)>=600:return await reply(429,{'error':'Service request limit reached; retry later'})
  self.window.append(now)
  routes={'/':('index.html',b'text/html; charset=utf-8'),'/style.css':('style.css',b'text/css; charset=utf-8'),'/ui.js':('ui.js',b'application/javascript; charset=utf-8')}
  if method=='GET' and path in routes:
   f,m=routes[path];return await reply(200,(ROOT/f).read_bytes(),m)
  if (method,path) not in {('GET','/api/state'),('POST','/api/answer'),('POST','/api/hint'),('POST','/api/next'),('POST','/api/reset')}:return await reply(404,{'error':'Not found'})
  if method=='POST':
   if headers.get(b'content-type',b'').split(b';')[0]!=b'application/json':return await reply(415,{'error':'JSON required'})
   body=bytearray()
   import asyncio
   try:
    async with asyncio.timeout(5):
     while True:
      event=await receive()
      if event['type']=='http.disconnect':return
      body.extend(event.get('body',b''))
      if len(body)>1024:return await reply(413,{'error':'Invalid request size'})
      if not event.get('more_body',False):break
    data=json.loads(body)
    if not isinstance(data,dict):raise ValueError()
   except TimeoutError:return await reply(408,{'error':'Request timeout'})
   except (ValueError,UnicodeError):return await reply(400,{'error':'JSON object required'})
  # No await between session retrieval and state mutation: single-worker event loop.
  for k,(_,t) in list(self.sessions.items()):
   if now-t>3600:del self.sessions[k]
  cookies=SimpleCookie()
  try:cookies.load(headers.get(b'cookie',b'').decode())
  except Exception:pass
  key=cookies['__Host-as_session'].value if '__Host-as_session' in cookies else None
  cookie=None
  if key not in self.sessions:
   if len(self.sessions)>=128:del self.sessions[min(self.sessions,key=lambda k:self.sessions[k][1])]
   key=secrets.token_urlsafe(24);self.sessions[key]=(Session(self.kb),now);cookie=key
  s,_=self.sessions[key];self.sessions[key]=(s,now)
  try:
   if path=='/api/answer':s.submit(data.get('answer'))
   elif path=='/api/hint':s.hint()
   elif path=='/api/next':s.next()
   elif path=='/api/reset':
    del self.sessions[key];key=secrets.token_urlsafe(24);s=Session(self.kb);self.sessions[key]=(s,now);cookie=key
  except (ValueError,TypeError) as e:return await reply(400,{'error':str(e)},cookie=cookie)
  return await reply(200,s.state(),cookie=cookie)
app=TutorASGI()
