"""Deterministic ontology-backed tutoring engine. No machine-learned probabilities."""
from pathlib import Path
from fractions import Fraction
from dataclasses import dataclass,field
import re
from rdflib import Graph, RDF, RDFS, Namespace
N=Namespace('https://example.org/algebrasense#')
ROOT=Path(__file__).parent
THRESHOLD=3

def ident(uri): return str(uri).split('#')[-1]
class Knowledge:
 def __init__(self,path=ROOT/'algebra.owl'):
  self.g=Graph().parse(str(path),format='xml'); self.skills={}; self.questions={}; self.rules={}
  def one(s,p):
   values=list(self.g.objects(s,p));
   if len(values)!=1: raise ValueError(f'Expected exactly one {p} for {s}')
   return values[0]
  for s in self.g.subjects(RDF.type,N.Skill):
   self.skills[ident(s)]={'label':str(one(s,RDFS.label)),'hint':str(one(s,N.hint)),'order':int(one(s,N.sequence)),'pre':[ident(p) for p in self.g.objects(s,N.requires)]}
  for r in self.g.subjects(RDF.type,N.Misconception):self.rules[ident(r)]={'label':str(one(r,RDFS.label)),'feedback':str(one(r,N.feedback)),'kind':str(one(r,N.ruleKind))}
  for q in self.g.subjects(RDF.type,N.Question):
   a,b,c,order=[int(one(q,N[p])) for p in ['a','b','c','order']]; skill=ident(one(q,N.hasSkill)); rules=[ident(r) for r in self.g.objects(q,N.possibleError)]
   if not a or skill not in self.skills or not rules or any(r not in self.rules for r in rules): raise ValueError('Invalid question')
   if 'generic' not in [self.rules[r]['kind'] for r in rules]:raise ValueError('Fallback rule missing')
   self.questions[ident(q)]={'skill':skill,'a':a,'b':b,'c':c,'order':order,'rules':rules}
  self.ordered=sorted(self.skills,key=lambda k:self.skills[k]['order']); self.bank={k:sorted([q for q,v in self.questions.items() if v['skill']==k],key=lambda q:self.questions[q]['order']) for k in self.ordered}
  if not self.skills or any(len(v)<THRESHOLD for v in self.bank.values()):raise ValueError('Insufficient skill questions')
  def check(k,active):
   if k in active or k not in self.skills:raise ValueError('Invalid prerequisite graph')
   for p in self.skills[k]['pre']:check(p,active|{k})
  for k in self.skills:check(k,set())
 def equation(self,q):
  d=self.questions[q]; a,b,c=d['a'],d['b'],d['c']; ax='x' if a==1 else '-x' if a==-1 else f'{a}x'; return ax+(f' + {b}' if b>0 else f' − {-b}' if b<0 else '')+f' = {c}'
 def answer(self,q):
  d=self.questions[q];return Fraction(d['c']-d['b'],d['a'])
 def feedback(self,q,x):
  d=self.questions[q];a,b,c=d['a'],d['b'],d['c']; correct=self.answer(q)
  candidates={'inverse':Fraction(c+b,a) if b else None,'divide':Fraction(c-b) if a!=1 else None,'sign':-correct if correct else None,'ignore':Fraction(c,a) if b else None}
  matches=[self.rules[r] for r in d['rules'] if self.rules[r]['kind']!='generic' and candidates.get(self.rules[r]['kind'])==x]
  matches.sort(key=lambda r:r['kind'])
  if len(matches)==1:return 'Possible misconception: '+matches[0]['label']+'. '+matches[0]['feedback']
  if len(matches)>1:return 'Several error patterns fit this answer; the cause is uncertain. '+self.generic(q)
  return self.generic(q)
 def generic(self,q):return next(self.rules[r]['feedback'] for r in self.questions[q]['rules'] if self.rules[r]['kind']=='generic')
 def worked(self,q):
  d=self.questions[q];a,b,c=d['a'],d['b'],d['c']; n=c-b; return f'Subtract ({b}) from both sides: {a}x = {n}. Divide by ({a}): x = {self.answer(q)}. Check: ({a}) × ({self.answer(q)}) + ({b}) = {c}.'

def parse_answer(value):
 if not isinstance(value,str) or len(value)>40 or not re.fullmatch(r'[+-]?(?:\d+(?:\.\d+)?|\d+/[1-9]\d*)',value.strip()):raise ValueError('Enter an integer, decimal or fraction (e.g. -3, 2.5, 1/2).')
 return Fraction(value.strip())
@dataclass
class Session:
 kb:Knowledge
 mastered:dict=field(default_factory=dict)
 seen:dict=field(default_factory=dict)
 attempts:int=0
 correct:int=0
 hint_count:int=0
 q:str|None=None
 used_hint:bool=False
 wrong:int=0
 solved:bool=False
 message:str=''
 reason:str=''
 def __post_init__(self):
  self.mastered={k:set() for k in self.kb.ordered};self.seen={k:0 for k in self.kb.ordered};self.select()
 def select(self):
  available=[k for k in self.kb.ordered if len(self.mastered[k])<THRESHOLD and all(len(self.mastered[p])>=THRESHOLD for p in self.kb.skills[k]['pre'])]
  if not available:self.q=None;self.reason='All skills meet the practice threshold. This is not a validated mastery assessment.';return
  k=available[0];bank=self.kb.bank[k];self.q=next(q for q in (bank[(self.seen[k]+i)%len(bank)] for i in range(len(bank))) if q not in self.mastered[k]);self.seen[k]=(bank.index(self.q)+1)%len(bank);self.used_hint=False;self.wrong=0;self.solved=False;self.message='';pre=self.kb.skills[k]['pre'];self.reason=f"Selected {self.kb.skills[k]['label']}: {len(self.mastered[k])}/{THRESHOLD} distinct independent successes; "+('prerequisites met: '+', '.join(self.kb.skills[p]['label'] for p in pre) if pre else 'no prerequisite skills')+'.'
 def hint(self):
  if not self.q or self.solved:raise ValueError('No active unsolved question.')
  self.used_hint=True;self.hint_count+=1; self.message=self.kb.skills[self.kb.questions[self.q]['skill']]['hint']
 def submit(self,value):
  if not self.q or self.solved:raise ValueError('Choose the next question first.')
  x=parse_answer(value);self.attempts+=1
  if x==self.kb.answer(self.q):
   self.correct+=1;self.solved=True;k=self.kb.questions[self.q]['skill']; independent=not self.used_hint and not self.wrong
   if independent:self.mastered[k].add(self.q)
   self.message='Correct! '+self.kb.worked(self.q)+(' Independent success recorded.' if independent else ' Supported practice: another independent success is needed.')
  else:self.wrong+=1;self.message=self.kb.feedback(self.q,x)
 def next(self):
  if not self.q or not self.solved:raise ValueError('Solve the current question before continuing.')
  self.select()
 def state(self):
  return {'question':self.kb.equation(self.q) if self.q else None,'question_id':self.q,'skill':self.kb.skills[self.kb.questions[self.q]['skill']]['label'] if self.q else 'Complete','solved':self.solved,'message':self.message if self.q else 'Practice pathway complete. Reset to practise again.','reason':self.reason,'attempts':self.attempts,'correct':self.correct,'hints':self.hint_count,'skills':[{'name':self.kb.skills[k]['label'],'count':len(self.mastered[k]),'target':THRESHOLD,'unlocked':all(len(self.mastered[p])>=THRESHOLD for p in self.kb.skills[k]['pre'])} for k in self.kb.ordered]}
