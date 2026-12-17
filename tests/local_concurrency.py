"""Small concurrent-client test of the loopback development server (not production)."""
import sys,time,threading,http.client,json,statistics
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app import make_server
server=make_server(0);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
def worker(i):
 cookie=None;lat=[]
 for j in range(25):
  conn=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=10); start=time.perf_counter()
  conn.request('GET','/api/state',headers={'Cookie':cookie} if cookie else {});r=conn.getresponse();body=json.loads(r.read());lat.append((time.perf_counter()-start)*1000)
  assert r.status==200 and body['question_id']=='add_1' and body['attempts']==0
  if not cookie:cookie=r.getheader('Set-Cookie').split(';')[0]
  conn.close()
 return cookie,lat
try:
 with ThreadPoolExecutor(max_workers=8) as pool:results=list(pool.map(worker,range(8)))
 assert len({x[0] for x in results})==8
 lat=sorted(t for _,ts in results for t in ts)
 print('8 concurrent clients, 25 sequential state reads per client; 200/200 successful; 8 distinct session tokens.')
 print(f'Median {statistics.median(lat):.3f} ms; p95 {lat[189]:.3f} ms; max {lat[-1]:.3f} ms.')
 print('Loopback single-threaded development server only; not public load or production capacity evidence.')
finally:server.shutdown();server.server_close();thread.join()
