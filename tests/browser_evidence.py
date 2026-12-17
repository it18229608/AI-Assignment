"""Optional browser verification. Requires playwright and installed Chromium."""
from pathlib import Path
import sys, threading,time,json,statistics,http.client,shutil
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app import make_server
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1];E=ROOT/'evidence';E.mkdir(exist_ok=True)
s=make_server(0);t=threading.Thread(target=s.serve_forever,daemon=True);t.start();url=f'http://127.0.0.1:{s.server_port}'
results=[]
try:
 with sync_playwright() as p:
  browser=p.chromium.launch(executable_path=shutil.which('chromium') or shutil.which('chromium-browser'),headless=True,args=['--no-sandbox']);page=browser.new_page(viewport={'width':1360,'height':960});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  page.goto(url);expect(page.locator('#equation')).to_have_text('x + 5 = 12');page.screenshot(path=str(E/'01_initial.png'),full_page=True);results.append('Initial UI and ontology question: PASS')
  page.locator('#answer').fill('17');page.locator('#submit').click();expect(page.locator('#feedback')).to_contain_text('Wrong inverse operation');page.screenshot(path=str(E/'02_feedback.png'),full_page=True);results.append('Misconception feedback: PASS')
  page.locator('#hint').click();expect(page.locator('#feedback')).to_contain_text('Reverse the constant');page.locator('#answer').fill('7');page.locator('#submit').click();expect(page.locator('#feedback')).to_contain_text('Supported practice');page.locator('#next').click();expect(page.locator('#equation')).to_have_text('x − 4 = 9');results.append('Hint and retry do not count as independent: PASS')
  # Read known ontology answers (test driver only) for independent successes.
  for i in range(12):
   state=page.request.get(url+'/api/state').json(); q=state['question_id'];page.locator('#answer').fill(str(s.kb.answer(q)));page.locator('#submit').click();expect(page.locator('#feedback')).to_contain_text('Independent success recorded');page.locator('#next').click();expect(page.locator('#equation')).not_to_have_text(state['question'])
  expect(page.locator('#equation')).to_have_text('Pathway complete!');expect(page.locator('#done')).to_have_text('4 / 4');page.screenshot(path=str(E/'03_complete.png'),full_page=True);results.append('Full browser adaptive pathway: PASS')
  page.on('dialog',lambda d:d.accept());page.locator('#reset').click();expect(page.locator('#attempts')).to_have_text('0');results.append('Restart: PASS')
  page.set_viewport_size({'width':390,'height':844});page.screenshot(path=str(E/'04_mobile.png'),full_page=True);assert page.evaluate('document.documentElement.scrollWidth <= innerWidth');results.append('390px viewport no horizontal overflow: PASS')
  assert not errors,errors;results.append('No uncaught JavaScript errors: PASS');browser.close()
 # sequential local HTTP read requests on a reused session, not concurrent load
 c=http.client.HTTPConnection('127.0.0.1',s.server_port);c.request('GET','/api/state');r=c.getresponse();cookie=r.getheader('Set-Cookie').split(';')[0];r.read();c.close();times=[]
 for _ in range(200):
  c=http.client.HTTPConnection('127.0.0.1',s.server_port);a=time.perf_counter();c.request('GET','/api/state',headers={'Cookie':cookie});r=c.getresponse();assert r.status==200;r.read();times.append((time.perf_counter()-a)*1000);c.close()
 metrics={'requests':len(times),'median_ms':round(statistics.median(times),3),'p95_ms':round(sorted(times)[189],3),'max_ms':round(max(times),3)};(E/'performance.json').write_text(json.dumps(metrics,indent=2));results.append('200 sequential local state reads: PASS')
finally:s.shutdown();s.server_close();t.join();(E/'browser_results.txt').write_text('\n'.join(results)+'\n')
print('\n'.join(results));print(metrics)
