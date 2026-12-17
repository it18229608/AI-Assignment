"""Sequential loopback benchmark; no concurrent load or real learners."""
import sys,threading,time,http.client,statistics,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app import make_server
s=make_server(0);t=threading.Thread(target=s.serve_forever,daemon=True);t.start();times=[]
try:
 c=http.client.HTTPConnection('127.0.0.1',s.server_port);c.request('GET','/api/state');r=c.getresponse();cookie=r.getheader('Set-Cookie').split(';')[0];r.read();c.close()
 for _ in range(200):
  c=http.client.HTTPConnection('127.0.0.1',s.server_port);a=time.perf_counter();c.request('GET','/api/state',headers={'Cookie':cookie});r=c.getresponse();assert r.status==200;r.read();times.append((time.perf_counter()-a)*1000);c.close()
 metrics={'requests':len(times),'median_ms':round(statistics.median(times),3),'p95_ms':round(sorted(times)[189],3),'max_ms':round(max(times),3)};print(metrics);(Path(__file__).resolve().parents[1]/'evidence'/'performance.json').write_text(json.dumps(metrics,indent=2))
finally:s.shutdown();s.server_close();t.join()
