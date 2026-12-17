"""Real TLS integration checks, with a temporary locally trusted certificate."""
import http.client,ssl,subprocess,tempfile,sys,os,time,socket,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as tmp:
 key=Path(tmp)/'key.pem'; cert=Path(tmp)/'cert.pem'
 subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-keyout',str(key),'-out',str(cert),'-days','1','-subj','/CN=127.0.0.1','-addext','subjectAltName=IP:127.0.0.1'],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
 host=f'127.0.0.1:{port}';origin=f'https://{host}';ctx=ssl.create_default_context(cafile=str(cert));env={**os.environ,'ALGEBRA_ORIGIN':origin}
 proc=subprocess.Popen([sys.executable,'-m','uvicorn','deployment:app','--host','127.0.0.1','--port',str(port),'--ssl-keyfile',str(key),'--ssl-certfile',str(cert),'--workers','1','--limit-concurrency','32','--timeout-keep-alive','5','--no-proxy-headers','--no-access-log','--no-server-header','--lifespan','off'],cwd=ROOT,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
 def req(path,method='GET',data=None,headers=None):
  c=http.client.HTTPSConnection('127.0.0.1',port,context=ctx,timeout=3)
  try:
   h={'Origin':origin,'Content-Type':'application/json'};h.update(headers or {});c.request(method,path,body=json.dumps(data) if data is not None else None,headers=h);r=c.getresponse();return r.status,dict(r.getheaders()),r.read()
  finally:c.close()
 checks=[]
 def check(name,cond):
  assert cond,name;checks.append(name);print(name+' : PASS',flush=True)
 try:
  for i in range(50):
   try:r=req('/');break
   except OSError:time.sleep(.1)
  else:raise RuntimeError('Staging service unavailable')
  check('TLS certificate and IP hostname verified; HTML served',r[0]==200 and b'AlgebraSense' in r[2]);h={k.lower():v for k,v in r[1].items()};check('Security headers present',all(k in h for k in ['strict-transport-security','content-security-policy','x-frame-options','x-content-type-options','permissions-policy']))
  r=req('/api/state');h={k.lower():v for k,v in r[1].items()};cookie=h['set-cookie'].split(';')[0];check('Secure host-only session cookie',all(s in h['set-cookie'] for s in ['__Host-as_session=','Secure','HttpOnly','SameSite=Strict','Path=/']) and 'Domain=' not in h['set-cookie'])
  check('Cross-origin POST rejected',req('/api/hint','POST',{}, {'Origin':'https://evil.example','Cookie':cookie})[0]==403)
  check('Wrong Host rejected',req('/',headers={'Host':'evil.example'})[0]==403)
  check('Path traversal blocked',req('/../../algebra.owl')[0]==404)
  check('Oversized request rejected',req('/api/answer','POST',{'answer':'1'*2000},{'Cookie':cookie})[0]==413)
  check('Incorrect content type rejected',req('/api/answer','POST',{'answer':'7'},{'Cookie':cookie,'Content-Type':'text/plain'})[0]==415)
  check('Non-object JSON rejected',req('/api/answer','POST',[],{'Cookie':cookie})[0]==400)
  check('Invalid numeric input rejected',req('/api/answer','POST',{'answer':'<script>'},{'Cookie':cookie})[0]==400)
  r=req('/api/answer','POST',{'answer':'7'},{'Cookie':cookie});check('Actual ontology-backed answer over TLS',r[0]==200 and json.loads(r[2])['skills'][0]['count']==1)
  check('Separate learner session isolated',json.loads(req('/api/state')[2])['attempts']==0)
  r=req('/api/reset','POST',{}, {'Cookie':cookie});newcookie={k.lower():v for k,v in r[1].items()}['set-cookie'].split(';')[0];check('Reset rotates token and clears state',newcookie!=cookie and json.loads(r[2])['attempts']==0)
  check('Old session token no longer retrieves previous state',json.loads(req('/api/state',headers={'Cookie':cookie})[2])['attempts']==0)
  print(f'{len(checks)}/{len(checks)} HTTPS checks passed. Loopback staging only; temporary certificate, not public deployment.')
 finally:
  proc.terminate();out,_=proc.communicate(timeout=10);print(out)
