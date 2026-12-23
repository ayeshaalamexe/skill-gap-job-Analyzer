"""Builds the ontology (TBox) and the facts (ABox) as RDF and runs OWL-RL reasoning.
get_kb() -> (asserted_graph, inferred_graph)"""
import re
from pathlib import Path
import owlrl
from rdflib import Graph, Namespace, Literal, RDF, RDFS, OWL, XSD
from rdflib.namespace import SKOS
from .seed_data import SKILLS, JOBS, CANDIDATES

EX = Namespace("http://example.org/jobmatch#")
ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
EDU_RANK = {"None": 0, "Bachelor": 1, "Master": 2, "PhD": 3}
_CACHE = {}


def local(label):
    """'Scikit-learn' -> 'ScikitLearn', 'C++' -> 'CPlusPlus' (URI-safe local name)."""
    label = label.replace("C++", "CPlusPlus").replace("C#", "CSharp")
    return "".join(w[:1].upper() + w[1:] for w in re.split(r"[^A-Za-z0-9]+", label) if w) or "X"


def _bind(g):
    g.bind("ex", EX); g.bind("skos", SKOS); g.bind("owl", OWL)
    return g


def build_ontology():
    g = _bind(Graph())
    classes = {"Skill": "Skill", "ProgrammingLanguage": "Programming Language", "Framework": "Framework",
               "Tool": "Tool", "Domain": "Domain / Concept", "Job": "Job", "Candidate": "Candidate"}
    for c, lab in classes.items():
        g.add((EX[c], RDF.type, OWL.Class)); g.add((EX[c], RDFS.label, Literal(lab)))
    for c in ("ProgrammingLanguage", "Framework", "Tool", "Domain"):
        g.add((EX[c], RDFS.subClassOf, EX.Skill))
    for a, b in ((EX.Skill, EX.Job), (EX.Skill, EX.Candidate), (EX.Job, EX.Candidate)):
        g.add((a, OWL.disjointWith, b))
    obj = {"subSkillOf": (EX.Skill, EX.Skill), "requiresPrerequisite": (EX.Skill, EX.Skill),
           "hasSkill": (EX.Candidate, EX.Skill), "requires": (EX.Job, EX.Skill),
           "requiresMandatory": (EX.Job, EX.Skill), "requiresOptional": (EX.Job, EX.Skill)}
    for p, (d, r) in obj.items():
        g.add((EX[p], RDF.type, OWL.ObjectProperty)); g.add((EX[p], RDFS.domain, d)); g.add((EX[p], RDFS.range, r))
    g.add((EX.subSkillOf, RDF.type, OWL.TransitiveProperty))
    g.add((EX.requiresMandatory, RDFS.subPropertyOf, EX.requires))
    g.add((EX.requiresOptional, RDFS.subPropertyOf, EX.requires))
    g.add((EX.isRequiredBy, RDF.type, OWL.ObjectProperty)); g.add((EX.isRequiredBy, OWL.inverseOf, EX.requires))
    for p, d, r in (("yearsExperience", EX.Candidate, XSD.integer), ("educationLevel", EX.Candidate, XSD.string),
                    ("minYearsExperience", EX.Job, XSD.integer), ("minEducation", EX.Job, XSD.string)):
        g.add((EX[p], RDF.type, OWL.DatatypeProperty)); g.add((EX[p], RDFS.domain, d)); g.add((EX[p], RDFS.range, r))
    return g


def build_facts():
    g = _bind(Graph())
    for label, cls, parents, prereqs, aliases in SKILLS:
        s = EX[local(label)]
        g.add((s, RDF.type, EX[cls])); g.add((s, RDFS.label, Literal(label)))
        for a in aliases: g.add((s, SKOS.altLabel, Literal(a)))
        for p in parents: g.add((s, EX.subSkillOf, EX[local(p)]))
        for p in prereqs: g.add((s, EX.requiresPrerequisite, EX[local(p)]))
    for title, mand, opt, yrs, edu in JOBS:
        j = EX[local(title)]
        g.add((j, RDF.type, EX.Job)); g.add((j, RDFS.label, Literal(title)))
        for m in mand: g.add((j, EX.requiresMandatory, EX[local(m)]))
        for o in opt: g.add((j, EX.requiresOptional, EX[local(o)]))
        g.add((j, EX.minYearsExperience, Literal(yrs, datatype=XSD.integer))); g.add((j, EX.minEducation, Literal(edu)))
    for name, skills, yrs, edu in CANDIDATES:
        c = EX[local(name)]
        g.add((c, RDF.type, EX.Candidate)); g.add((c, RDFS.label, Literal(name)))
        for s in skills: g.add((c, EX.hasSkill, EX[local(s)]))
        g.add((c, EX.yearsExperience, Literal(yrs, datatype=XSD.integer))); g.add((c, EX.educationLevel, Literal(edu)))
    return g


def reason(asserted):
    """Copy the asserted graph and add everything OWL 2 RL entails."""
    inferred = _bind(Graph())
    for t in asserted: inferred.add(t)
    owlrl.DeductiveClosure(owlrl.OWLRL_Semantics, axiomatic_triples=False, datatype_axioms=False).expand(inferred)
    return inferred


def get_kb(rebuild=False):
    if _CACHE and not rebuild: return _CACHE["a"], _CACHE["i"]
    onto_f, kb_f = DATA / "ontology.ttl", DATA / "kb.ttl"
    if rebuild or not (onto_f.exists() and kb_f.exists()):
        DATA.mkdir(exist_ok=True)
        build_ontology().serialize(onto_f, format="turtle"); build_facts().serialize(kb_f, format="turtle")
    asserted = _bind(Graph()); asserted.parse(onto_f, format="turtle"); asserted.parse(kb_f, format="turtle")
    _CACHE.update(a=asserted, i=reason(asserted))
    return _CACHE["a"], _CACHE["i"]
