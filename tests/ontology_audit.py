"""Closed-world integrity audit, not an OWL DL reasoner."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from engine import Knowledge,N
from rdflib import RDF,RDFS,OWL,XSD,Literal
from collections import Counter
k=Knowledge();g=k.g
checks=[]
def check(name,condition):
 assert condition,name
 checks.append(name+' : PASS')
check('RDF/XML parses and application loader accepts graph',len(g)>0)
check('Skill/Question/Misconception disjoint asserted memberships',all(not(set(g.subjects(RDF.type,a))&set(g.subjects(RDF.type,b))) for a,b in [(N.Skill,N.Question),(N.Skill,N.Misconception),(N.Question,N.Misconception)]))
check('All 3 object properties have domain and range',all(len(list(g.objects(p,RDFS.domain)))==len(list(g.objects(p,RDFS.range)))==1 for p in [N.hasSkill,N.requires,N.possibleError]))
check('All object property assertions satisfy explicit domain and range',all((s,RDF.type,d) in g and (o,RDF.type,r) in g for p in [N.hasSkill,N.requires,N.possibleError] for d in g.objects(p,RDFS.domain) for r in g.objects(p,RDFS.range) for s,o in g.subject_objects(p)))
check('Question exact-cardinality axioms and asserted values',all(any((r,OWL.onProperty,p) in g and (r,OWL.cardinality,Literal(1,datatype=XSD.nonNegativeInteger)) in g for r in g.objects(N.Question,RDFS.subClassOf)) and all(len(list(g.objects(q,p)))==1 for q in g.subjects(RDF.type,N.Question)) for p in [N.hasSkill,N.a,N.b,N.c,N.order]))
check('All 24 equations satisfy their exact rational solution',len(k.questions)==24 and all(v['a']*k.answer(q)+v['b']==v['c'] for q,v in k.questions.items()))
check('Four skills and six questions per skill',len(k.skills)==4 and all(len(v)==6 for v in k.bank.values()))
check('Prerequisites valid and acyclic (Knowledge loader)',all(p in k.skills and p!=s for s,v in k.skills.items() for p in v['pre']))
check('Every question has exactly one matching question subclass',all(sum((q,RDF.type,c) in g for c in [N.AdditiveQuestion,N.MultiplicativeQuestion,N.TwoStepQuestion,N.NegativeCoefficientQuestion])==1 for q in g.subjects(RDF.type,N.Question)))
check('All integer data assertions use integer datatype',all(o.datatype==XSD.integer for p in [N.a,N.b,N.c,N.order,N.sequence] for o in g.objects(None,p)))
print('\n'.join(checks));print(f'{len(checks)}/{len(checks)} passed; {len(g)} triples. Not HermiT classification or proof of OWL consistency.')
