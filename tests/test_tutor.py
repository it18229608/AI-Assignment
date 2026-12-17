import unittest, tempfile, threading, http.client,json
from pathlib import Path
from fractions import Fraction
from rdflib import Graph, Literal
from engine import Knowledge,Session,parse_answer,N
from app import make_server
class EngineTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.k=Knowledge()
 def test_bank_count(self):self.assertEqual(len(self.k.questions),24)
 def test_all_solutions(self):
  for q,d in self.k.questions.items():
   with self.subTest(q=q):self.assertEqual(d['a']*self.k.answer(q)+d['b'],d['c'])
 def test_exact_fractions(self):self.assertEqual(parse_answer('2.50'),Fraction(5,2));self.assertEqual(parse_answer('-3/2'),Fraction(-3,2))
 def test_invalid_input(self):
  for bad in ['', '1/0','NaN','1e9','<script>','2+2','9'*41,None]:
   with self.subTest(bad=bad):self.assertRaises(ValueError,parse_answer,bad)
 def test_start(self):self.assertEqual(Session(self.k).q,'add_1')
 def test_prerequisites(self):self.assertEqual([s['unlocked'] for s in Session(self.k).state()['skills']],[True,True,False,False])
 def test_wrong_answer(self):
  s=Session(self.k);s.submit('17');self.assertIn('Wrong inverse operation',s.message);self.assertFalse(s.solved)
 def test_correct(self):
  s=Session(self.k);s.submit('7');self.assertEqual(len(s.mastered['add']),1);self.assertTrue(s.solved)
 def test_hinted_not_independent(self):
  s=Session(self.k);s.hint();s.submit('7');self.assertEqual(len(s.mastered['add']),0)
 def test_retry_not_independent(self):
  s=Session(self.k);s.submit('0');s.submit('7');self.assertEqual(len(s.mastered['add']),0)
 def test_duplicate_submit_rejected(self):
  s=Session(self.k);s.submit('7');self.assertRaises(ValueError,s.submit,'7')
 def test_skip_rejected(self):self.assertRaises(ValueError,Session(self.k).next)
 def test_progression(self):
  s=Session(self.k);order=[]
  while s.q:
   order.append(self.k.questions[s.q]['skill']);s.submit(str(self.k.answer(s.q)));s.next()
  self.assertEqual(order,['add']*3+['mul']*3+['two']*3+['neg']*3);self.assertEqual(s.correct,12)
 def test_remediation(self):
  s=Session(self.k);s.submit('0');s.submit('7');s.next();self.assertEqual(s.q,'add_2');self.assertEqual(len(s.mastered['add']),0)
 def test_generic_feedback(self):self.assertIn('Substitute your answer',self.k.feedback('two_1',Fraction(999)))
 def test_live_ontology_change(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/'changed.owl';g=Graph().parse(str(Path(__file__).resolve().parents[1]/'algebra.owl'));g.set((N.add,N.hint,Literal('Changed hint from ontology.')));g.serialize(str(p),format='xml');s=Session(Knowledge(p));s.hint();self.assertEqual(s.message,'Changed hint from ontology.')
 def test_zero_coeff_rejected(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/'bad.owl';g=Graph().parse(str(Path(__file__).resolve().parents[1]/'algebra.owl'));g.set((N.add_1,N.a,Literal(0)));g.serialize(str(p),format='xml');self.assertRaises(ValueError,Knowledge,p)
 def test_cycle_rejected(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/'bad.owl';g=Graph().parse(str(Path(__file__).resolve().parents[1]/'algebra.owl'));g.add((N.add,N.requires,N.two));g.serialize(str(p),format='xml');self.assertRaises(ValueError,Knowledge,p)
class HTTPTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.s=make_server(0);cls.t=threading.Thread(target=cls.s.serve_forever,daemon=True);cls.t.start();cls.host=f'127.0.0.1:{cls.s.server_port}'
 @classmethod
 def tearDownClass(cls):cls.s.shutdown();cls.s.server_close();cls.t.join()
 def req(self,path,method='GET',data=None,headers=None):
  c=http.client.HTTPConnection('127.0.0.1',self.s.server_port,timeout=3);h={'Origin':'http://'+self.host,'Content-Type':'application/json'};h.update(headers or {});c.request(method,path,body=json.dumps(data) if data is not None else None,headers=h);r=c.getresponse();result=(r.status,dict(r.getheaders()),r.read());c.close();return result
 def session(self):return self.req('/api/state')[1]['Set-Cookie'].split(';')[0]
 def test_html(self):r=self.req('/');self.assertEqual(r[0],200);self.assertIn(b'AlgebraSense',r[2])
 def test_headers(self):r=self.req('/');self.assertIn('Content-Security-Policy',r[1]);self.assertEqual(r[1]['X-Frame-Options'],'DENY')
 def test_origin(self):self.assertEqual(self.req('/api/hint','POST',{}, {'Origin':'https://evil.example'})[0],403)
 def test_host(self):self.assertEqual(self.req('/',headers={'Host':'evil.example'})[0],403)
 def test_invalid_json_shape(self):self.assertEqual(self.req('/api/answer','POST',[])[0],400)
 def test_payload_limit(self):self.assertEqual(self.req('/api/answer','POST',{'answer':'1'*2000})[0],413)
 def test_no_traversal(self):self.assertEqual(self.req('/../../algebra.owl')[0],404)
 def test_session_isolation(self):
  a,b=self.session(),self.session();self.req('/api/answer','POST',{'answer':'7'},{'Cookie':a});self.assertEqual(json.loads(self.req('/api/state',headers={'Cookie':b})[2])['attempts'],0)
 def test_answer_integration(self):
  c=self.session();r=self.req('/api/answer','POST',{'answer':'7'},{'Cookie':c});self.assertEqual(r[0],200);self.assertEqual(json.loads(r[2])['skills'][0]['count'],1)
 def test_reset(self):
  c=self.session();self.req('/api/answer','POST',{'answer':'7'},{'Cookie':c});r=self.req('/api/reset','POST',{}, {'Cookie':c});self.assertEqual(json.loads(r[2])['attempts'],0)
if __name__=='__main__':unittest.main()
