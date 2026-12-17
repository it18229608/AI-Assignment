"""Targeted evaluation of the actual OWL equivalence axiom, not a general DL reasoner.
Also checks a finite candidate interpretation of this project's supported axiom types.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from engine import Knowledge,N,ident
from rdflib import RDF,RDFS,OWL,XSD,URIRef,Literal,BNode
from rdflib.collection import Collection
k=Knowledge();g=k.g;cls=N.TwoStepPracticeQuestion
expr=g.value(cls,OWL.equivalentClass)
assert expr and (cls,RDFS.subClassOf,N.Question) in g
members=list(Collection(g,g.value(expr,OWL.intersectionOf)))
assert len(members)==2 and N.Question in members
r=next(m for m in members if m!=N.Question)
assert (r,RDF.type,OWL.Restriction) in g
p=g.value(r,OWL.onProperty); v=g.value(r,OWL.hasValue)
assert p==N.hasSkill and v==N.two
instances=set(g.subjects(RDF.type,N.Question)) & set(g.subjects(p,v))
assert not list(g.subjects(RDF.type,cls)), 'Membership must be derived, not asserted'
assert instances=={N[f'two_{i}'] for i in range(1,7)}
print('PASS: equivalentClass = Question AND (hasSkill VALUE two)')
print('PASS: six members derived by evaluating the stored expression: '+', '.join(sorted(map(ident,instances))))
print('PASS: no extra practice-class individual or manually asserted members')
# Construct an interpretation with a distinct object for each of the 33 named individuals.
classes={c for c in g.subjects(RDF.type,OWL.Class) if isinstance(c,URIRef)}
ext={c:set(g.subjects(RDF.type,c)) for c in classes};ext[cls]=instances
objects=set().union(*ext.values());assert len(objects)==33
assert cls not in objects
# Only supported class axioms, restrictions and property characteristics may occur.
assert set(g.subject_objects(OWL.equivalentClass))=={(cls,expr)}
assert set(g.subject_objects(OWL.intersectionOf))=={(expr,g.value(expr,OWL.intersectionOf))}
for sub,sup in g.subject_objects(RDFS.subClassOf):
 if sup in ext:assert ext[sub]<=ext[sup]
 else:
  assert (sup,RDF.type,OWL.Restriction) in g
  prop=g.value(sup,OWL.onProperty);card=g.value(sup,OWL.cardinality)
  assert card is not None and int(card)==1
  assert all(len(set(g.objects(i,prop)))==1 for i in ext[sub])
for a,b in g.subject_objects(OWL.disjointWith):assert not ext[a]&ext[b]
ops=set(g.subjects(RDF.type,OWL.ObjectProperty));dps=set(g.subjects(RDF.type,OWL.DatatypeProperty))
for prop in ops|dps:
 dom=g.value(prop,RDFS.domain); ran=g.value(prop,RDFS.range)
 for s,o in g.subject_objects(prop):
  assert s in ext[dom]
  if prop in ops:assert o in ext[ran]
  else:assert isinstance(o,Literal) and ((ran==XSD.string and o.datatype in (None,XSD.string) and not o.language) or o.datatype==ran)
 if (prop,RDF.type,OWL.FunctionalProperty) in g:assert all(len(set(g.objects(s,prop)))<=1 for s in objects)
 if (prop,RDF.type,OWL.IrreflexiveProperty) in g:assert all((s,prop,s) not in g for s in objects)
print('PASS: candidate interpretation satisfies checked subclass, disjointness, cardinality, domain/range, functional and irreflexive axioms')
print(f'Graph: {len(g)} triples; named domain classes: {len(classes)}; named individuals: {len(objects)}')
print('Scope: targeted expression evaluation and candidate-model checks only; HermiT/OWL-DL classification remains unexecuted.')
