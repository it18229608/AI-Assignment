"""Local-only HTTP service. Run python app.py and open http://127.0.0.1:8765."""
from http.server import BaseHTTPRequestHandler,HTTPServer
from http.cookies import SimpleCookie
from pathlib import Path
import json,secrets,time
from engine import Knowledge,Session
ROOT=Path(__file__).parent
class App(BaseHTTPRequestHandler):
 server_version='AlgebraSense/1.0';sys_version=''
 def respond(self,code,data,mime='application/json',cookie=None):
  body=json.dumps(data).encode() if mime=='application/json' else data
  self.send_response(code);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('X-Frame-Options','DENY');self.send_header('Referrer-Policy','no-referrer');self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
  if cookie:self.send_header('Set-Cookie',f'as_session={cookie}; HttpOnly; SameSite=Strict; Path=/')
  self.end_headers();self.wfile.write(body)
 def allowed_host(self):return self.headers.get('Host')==f'127.0.0.1:{self.server.server_port}'
 def session(self):
  now=time.monotonic(); sessions=self.server.sessions
  for k in list(sessions):
   if now-sessions[k][1]>3600:del sessions[k]
  c=SimpleCookie();
  try:c.load(self.headers.get('Cookie',''))
  except Exception:pass
  key=c['as_session'].value if 'as_session' in c else None
  if key in sessions:s=sessions[key][0];sessions[key]=(s,now);return s,None,key
  if len(sessions)>=128:del sessions[min(sessions,key=lambda k:sessions[k][1])]
  key=secrets.token_urlsafe(24);s=Session(self.server.kb);sessions[key]=(s,now);return s,key,key
 def do_GET(self):
  if not self.allowed_host():return self.respond(403,{'error':'Host not allowed'})
  routes={'/':('index.html','text/html; charset=utf-8'),'/style.css':('style.css','text/css; charset=utf-8'),'/ui.js':('ui.js','application/javascript; charset=utf-8')}
  if self.path in routes:
   f,m=routes[self.path];return self.respond(200,(ROOT/f).read_bytes(),m)
  if self.path=='/api/state':s,c,_=self.session();return self.respond(200,s.state(),cookie=c)
  self.respond(404,{'error':'Not found'})
 def do_POST(self):
  if not self.allowed_host() or self.headers.get('Origin')!=f'http://127.0.0.1:{self.server.server_port}':return self.respond(403,{'error':'Origin not allowed'})
  if self.path not in ['/api/answer','/api/hint','/api/next','/api/reset']:return self.respond(404,{'error':'Not found'})
  try:
   n=int(self.headers.get('Content-Length','0'))
   if n<2 or n>1024:return self.respond(413,{'error':'Invalid request size'})
   if self.headers.get('Content-Type','').split(';')[0]!='application/json':return self.respond(415,{'error':'JSON required'})
   data=json.loads(self.rfile.read(n));
   if not isinstance(data,dict):raise ValueError('JSON object required')
   s,c,key=self.session()
   if self.path=='/api/answer':s.submit(data.get('answer'))
   elif self.path=='/api/hint':s.hint()
   elif self.path=='/api/next':s.next()
   else:s=Session(self.server.kb);self.server.sessions[key]=(s,time.monotonic())
   return self.respond(200,s.state(),cookie=c)
  except (ValueError,TypeError,UnicodeError) as e:return self.respond(400,{'error':str(e)})
 def log_message(self,*args):pass

def make_server(port=8765):
 s=HTTPServer(('127.0.0.1',port),App);s.kb=Knowledge();s.sessions={};return s
if __name__=='__main__':
 s=make_server();print('AlgebraSense: http://127.0.0.1:8765 (Ctrl+C to stop)',flush=True)
 try:s.serve_forever()
 except KeyboardInterrupt:pass
 finally:s.server_close()
