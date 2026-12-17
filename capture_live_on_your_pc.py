"""Copy into AlgebraSense folder; requires Playwright Chromium. Captures actual local HTTP browser session."""
from pathlib import Path
import threading, datetime, shutil
from app import make_server
from playwright.sync_api import sync_playwright,expect
E=Path(__file__).resolve().parent/'live_screenshots';E.mkdir(exist_ok=True)
s=make_server(0);t=threading.Thread(target=s.serve_forever,daemon=True);t.start();url=f'http://127.0.0.1:{s.server_port}';log=[]
try:
 with sync_playwright() as p:
  browser=p.chromium.launch(headless=True);page=browser.new_page(viewport={'width':1360,'height':960});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  def cap(name):
   page.screenshot(path=str(E/(name+'.png')),full_page=True);log.append(name+' captured at '+datetime.datetime.now(datetime.timezone.utc).isoformat());print(log[-1],flush=True)
  page.goto(url);expect(page.locator('#equation')).to_have_text('x + 5 = 12');cap('11_Home_Interface')
  page.locator('#answer').fill('17');page.locator('#submit').click();expect(page.locator('#feedback')).to_contain_text('Wrong inverse operation');cap('12_Incorrect_Feedback')
  page.locator('#hint').click();expect(page.locator('#feedback')).to_contain_text('Reverse the constant');cap('13_Intelligent_Hint')
  page.locator('#answer').fill('7');page.locator('#submit').click();expect(page.locator('#feedback')).to_contain_text('Supported practice');cap('14_Correct_Feedback');page.locator('#next').click();expect(page.locator('#equation')).to_have_text('x − 4 = 9')
  for i in range(12):
   state=page.request.get(url+'/api/state').json();q=state['question_id'];page.locator('#answer').fill(str(s.kb.answer(q)));page.locator('#submit').click();expect(page.locator('#feedback')).to_contain_text('Independent success recorded')
   if i==0:cap('15_Worked_Solution_Independent')
   if i==1:cap('16_Skill_Progress')
   page.locator('#next').click();expect(page.locator('#equation')).not_to_have_text(state['question'])
   if i==5:cap('17_Adaptive_Progression')
  expect(page.locator('#done')).to_have_text('4 / 4');cap('18_Completed_Pathway');page.on('dialog',lambda d:d.accept());page.locator('#reset').click();expect(page.locator('#attempts')).to_have_text('0');cap('24_Session_Reset');page.set_viewport_size({'width':390,'height':844});assert page.evaluate('document.documentElement.scrollWidth <= innerWidth');cap('19_Mobile_Interface');assert not errors,errors;log.append('All browser checks completed with synthetic test inputs; no uncaught JS errors.');browser.close()
except Exception as e:
 log.append('FAILED: '+repr(e));raise
finally:
 s.shutdown();s.server_close();t.join();(E/'run_log.txt').write_text('Actual local HTTP browser test, not human usability or public deployment.\n'+url+'\n'+'\n'.join(log)+'\n',encoding='utf-8')
