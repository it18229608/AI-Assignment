"""Build the editable OWL 2 knowledge base in RDF/XML. Open and save in Protégé."""
from pathlib import Path
from rdflib import Graph, Namespace, Literal, BNode, RDF, RDFS, OWL, XSD, URIRef
from rdflib.collection import Collection
N=Namespace('https://example.org/algebrasense#')
BASE=Path(__file__).parent
SKILLS=[('add','Addition and subtraction','Reverse the constant using the same operation on both sides.',[]),('mul','Multiplication and division','Divide both sides by the non-zero coefficient.',[]),('two','Two-step equations','Subtract the constant before dividing by the coefficient.',['add','mul']),('neg','Negative coefficients','Reverse the constant, then divide by the signed coefficient.',['two'])]
# (coefficient, constant, right-hand side), all unique integer solutions
BANK={'add':[(1,5,12),(1,-4,9),(1,8,3),(1,-7,-2),(1,12,15),(1,-3,-10)],'mul':[(3,0,21),(5,0,-20),(2,0,14),(7,0,35),(4,0,-12),(6,0,48)],'two':[(3,5,20),(2,-4,10),(5,6,-9),(4,-7,9),(6,3,33),(7,-2,-23)],'neg':[(-2,3,11),(-3,-5,7),(-4,8,-12),(-5,-2,-17),(-6,9,21),(-7,4,-31)]}
RULES=[('inverse','Wrong inverse operation','Add/subtract the constant with its opposite sign; the same operation is applied to both sides.','inverse'),('divide','Forgot to divide','After isolating the term containing x, divide both sides by the coefficient.','divide'),('sign','Sign error','Check the sign when dividing by the coefficient and when subtracting a negative.','sign'),('ignore','Ignored constant','Remove the constant before dividing by the coefficient.','ignore'),('generic','Unclassified error','Substitute your answer into the original equation, then isolate x step by step.','generic')]
def build(path=BASE/'algebra.owl'):
 g=Graph(); g.bind('as',N); g.bind('owl',OWL); g.add((URIRef(str(N)[:-1]),RDF.type,OWL.Ontology))
 for c in ['Skill','Question','Misconception','AdditiveQuestion','MultiplicativeQuestion','TwoStepQuestion','NegativeCoefficientQuestion']:
  g.add((N[c],RDF.type,OWL.Class))
 for c in ['AdditiveQuestion','MultiplicativeQuestion','TwoStepQuestion','NegativeCoefficientQuestion']: g.add((N[c],RDFS.subClassOf,N.Question))
 for a,b in [('Skill','Question'),('Skill','Misconception'),('Question','Misconception')]: g.add((N[a],OWL.disjointWith,N[b]))
 for p,domain,range_ in [('hasSkill','Question','Skill'),('requires','Skill','Skill'),('possibleError','Question','Misconception')]:
  g.add((N[p],RDF.type,OWL.ObjectProperty)); g.add((N[p],RDFS.domain,N[domain])); g.add((N[p],RDFS.range,N[range_]))
 g.add((N.hasSkill,RDF.type,OWL.FunctionalProperty)); g.add((N.requires,RDF.type,OWL.IrreflexiveProperty))
 for p,domain,range_ in [('a','Question',XSD.integer),('b','Question',XSD.integer),('c','Question',XSD.integer),('hint','Skill',XSD.string),('feedback','Misconception',XSD.string),('ruleKind','Misconception',XSD.string),('sequence','Skill',XSD.integer),('order','Question',XSD.integer)]:
  g.add((N[p],RDF.type,OWL.DatatypeProperty)); g.add((N[p],RDFS.domain,N[domain])); g.add((N[p],RDFS.range,range_)); g.add((N[p],RDF.type,OWL.FunctionalProperty))
 for p in [N.hasSkill,N.a,N.b,N.c,N.order]:
  restriction=BNode(); g.add((restriction,RDF.type,OWL.Restriction)); g.add((restriction,OWL.onProperty,p)); g.add((restriction,OWL.cardinality,Literal(1,datatype=XSD.nonNegativeInteger))); g.add((N.Question,RDFS.subClassOf,restriction))
 for i,(key,label,hint,prereq) in enumerate(SKILLS):
  s=N[key]; g.add((s,RDF.type,N.Skill)); g.add((s,RDFS.label,Literal(label))); g.add((s,N.hint,Literal(hint))); g.add((s,N.sequence,Literal(i)))
  for pre in prereq:g.add((s,N.requires,N[pre]))
 for key,label,feedback,kind in RULES:
  r=N['error_'+key]; g.add((r,RDF.type,N.Misconception)); g.add((r,RDFS.label,Literal(label))); g.add((r,N.feedback,Literal(feedback))); g.add((r,N.ruleKind,Literal(kind)))
 for k,qs in BANK.items():
  subclass={'add':'AdditiveQuestion','mul':'MultiplicativeQuestion','two':'TwoStepQuestion','neg':'NegativeCoefficientQuestion'}[k]
  for i,(a,b,c) in enumerate(qs):
   q=N[f'{k}_{i+1}']; g.add((q,RDF.type,N.Question)); g.add((q,RDF.type,N[subclass])); g.add((q,N.hasSkill,N[k]));
   for p,v in [('a',a),('b',b),('c',c),('order',i)]:g.add((q,N[p],Literal(v)))
   for rule in ['inverse','divide','sign','ignore','generic']:g.add((q,N.possibleError,N['error_'+rule]))
 # Define an inferred practice class; do not assert its instances manually.
 cls=N.TwoStepPracticeQuestion; expr=BNode(); restriction=BNode(); members=BNode()
 g.add((cls,RDF.type,OWL.Class)); g.add((cls,RDFS.subClassOf,N.Question)); g.add((cls,OWL.equivalentClass,expr)); g.add((expr,RDF.type,OWL.Class)); g.add((expr,OWL.intersectionOf,members)); Collection(g,members,[N.Question,restriction]); g.add((restriction,RDF.type,OWL.Restriction)); g.add((restriction,OWL.onProperty,N.hasSkill)); g.add((restriction,OWL.hasValue,N.two))
 g.serialize(destination=str(path),format='xml'); return g
if __name__=='__main__':print(f'Written {len(build())} triples to algebra.owl')
