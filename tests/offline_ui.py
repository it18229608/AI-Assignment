"""Offline DOM harness: actual UI JS/CSS with fetch replaced by an in-process engine bridge.
Not a live browser-to-HTTP test. Live HTTP is tested independently by test_tutor.py.
"""
from pathlib import Path
import sys, json,shutil
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from engine import Knowledge,Session
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1];E=ROOT/'evidence'; k=Knowledge();s=Session(k);results=[]
def bridge(source,path,opts=None):
 global s
 try:
  data=json.loads((opts or {}).get('body','{}'))
  if path=='/api/answer':s.submit(data.get('answer'))
  elif path=='/api/hint':s.hint()
  elif path=='/api/next':s.next()
  elif path=='/api/reset':s=Session(k)
  return {'ok':True,'data':s.state()}
 except ValueError as e:return {'ok':False,'data':{'error':str(e)}}
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path=shutil.which('chromium'),headless=True,args=['--no-sandbox']);page=browser.new_page(viewport={'width':1360,'height':960});errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.expose_binding('engineBridge',bridge)
 h=(ROOT/'index.html').read_text().replace('<link rel="stylesheet" href="/style.css">','<style>'+ (ROOT/'style.css').read_text()+'</style>').replace('<script defer src="/ui.js"></script>','')
 page.set_content(h);page.evaluate('window.fetch=async (path,opts)=>{const r=await engineBridge(path,opts);return {ok:r.ok,json:async()=>r.data}}');page.add_script_tag(content=(ROOT/'ui.js').read_text());expect(page.locator('#equation')).to_have_text('x + 5 = 12');page.screenshot(path=str(E/'01_initial.png'),full_page=True);results.append('Initial DOM render: PASS')
 page.locator('#answer').fill('17');page.locator('#submit').click();expect(page.locator('#feedback')).to_contain_text('Wrong inverse operation');page.screenshot(path=str(E/'02_feedback.png'),full_page=True);results.append('Incorrect answer feedback: PASS')
 page.locator('#hint').click();expect(page.locator('#feedback')).to_contain_text('Reverse the constant');page.locator('#answer').fill('7');page.locator('#submit').click();expect(page.locator('#feedback')).to_contain_text('Supported practice');page.locator('#next').click();expect(page.locator('#equation')).to_have_text('x − 4 = 9');results.append('Supported practice: PASS')
 for i in range(12):
  q=s.q;old=k.equation(q);page.locator('#answer').fill(str(k.answer(q)));page.locator('#submit').click();expect(page.locator('#feedback')).to_contain_text('Independent success recorded');page.locator('#next').click();expect(page.locator('#equation')).not_to_have_text(old)
 expect(page.locator('#done')).to_have_text('4 / 4');page.screenshot(path=str(E/'03_complete.png'),full_page=True);results.append('Complete adaptive pathway: PASS')
 page.on('dialog',lambda d:d.accept());page.locator('#reset').click();expect(page.locator('#attempts')).to_have_text('0');results.append('Restart: PASS');page.set_viewport_size({'width':390,'height':844});page.screenshot(path=str(E/'04_mobile.png'),full_page=True);assert page.evaluate('document.documentElement.scrollWidth <= innerWidth');results.append('390px viewport: PASS');assert not errors,errors;results.append('No uncaught JS errors: PASS');browser.close()
(E/'offline_ui_results.txt').write_text('Offline DOM harness, not live HTTP browser test.\n'+'\n'.join(results)+'\n');print('\n'.join(results))
