"""Dedicated KRR demonstration (deliverable 3.3): stored facts, OWL inference, 8 SPARQL queries, rules R1-R8.
Run:  python demo_krr.py   (output is also saved to results/krr_demo_output.txt)"""
import io, sys, contextlib
from pathlib import Path
from rdflib import RDF, RDFS
from krr.kb import EX, get_kb
from krr.reasoner import KRR, QUERIES, RULES

ROOT = Path(__file__).resolve().parent


def main():
    asserted, inferred = get_kb()
    k = KRR(inferred)
    print("=" * 78, "\nPART A — STORED KNOWLEDGE (RDF triples in data/kb.ttl)\n" + "=" * 78)
    print(f"Asserted triples: {len(asserted)} | after OWL-RL reasoning: {len(inferred)} (+{len(inferred) - len(asserted)} inferred)")
    print(f"Skills: {len(k.skill_labels())} | Jobs: {len(k.jobs())} | Candidates: {len(k.candidates())}")
    for t in [(EX.AliRaza, EX.hasSkill, EX.PyTorch), (EX.PyTorch, EX.subSkillOf, EX.DeepLearning),
              (EX.DeepLearning, EX.subSkillOf, EX.MachineLearning), (EX.MLEngineer, EX.requiresMandatory, EX.Docker),
              (EX.Kubernetes, EX.requiresPrerequisite, EX.Docker)]:
        print("  ", " ".join(k.label(x) if (x, RDFS.label, None) in asserted else x.split("#")[-1] for x in t))

    print("\n" + "=" * 78, "\nPART B — OWL-RL INFERENCE (facts NOT asserted, derived by the reasoner)\n" + "=" * 78)
    for s, p, o, why in [(EX.PyTorch, EX.subSkillOf, EX.MachineLearning, "owl:TransitiveProperty (PyTorch⊑DL⊑ML)"),
                         (EX.Python, EX.isRequiredBy, EX.DataScientist, "owl:inverseOf ex:requires"),
                         (EX.DataScientist, EX.requires, EX.Python, "rdfs:subPropertyOf (requiresMandatory ⊑ requires)"),
                         (EX.Python, RDF.type, EX.Skill, "rdfs:subClassOf (ProgrammingLanguage ⊑ Skill)")]:
        print(f"  {s.split('#')[-1]} {p.split('#')[-1]} {o.split('#')[-1]:<16} asserted={((s,p,o) in asserted)!s:<5} inferred={((s,p,o) in inferred)!s:<5} <- {why}")

    print("\n" + "=" * 78, "\nPART C — SPARQL QUERIES (expected vs actual)\n" + "=" * 78)
    demo = [("Q1", dict(CAND="Ali Raza"), "includes Machine Learning (implied by PyTorch)", lambda r: "Machine Learning" in {x["implied_skill"] for x in r}),
            ("Q2", dict(SKILL="Docker"), "5 jobs", lambda r: len(r) == 5),
            ("Q3", dict(CAND="Sara Khan", JOB="Data Scientist"), "['Machine Learning']", lambda r: [x["missing_skill"] for x in r] == ["Machine Learning"]),
            ("Q4", {}, "Python is #1 (6 jobs)", lambda r: r[0]["skill"] == "Python" and r[0]["jobs"] == "6"),
            ("Q5", dict(JOB="Backend Developer"), "['Zain Abbas']", lambda r: [x["candidate"] for x in r] == ["Zain Abbas"]),
            ("Q6", dict(SKILL="Deep Learning"), "ML, Python, Statistics", lambda r: [x["prerequisite"] for x in r] == ["Machine Learning", "Python", "Statistics"]),
            ("Q7", {}, "Fatima Noor claims PyTorch & OpenCV without Python", lambda r: {x["candidate"] for x in r} == {"Fatima Noor"} and len(r) == 2),
            ("Q8", dict(SKILL="Machine Learning"), "includes PyTorch, TensorFlow, Scikit-learn, NLP, spaCy ...", lambda r: {"PyTorch", "NLP", "spaCy"} <= {x["specialisation"] for x in r})]
    for key, params, expected, check in demo:
        rows = k.run(key, **params)
        print(f"\n{key}: {QUERIES[key]['title']}  {params}")
        print(f"  expected: {expected}")
        print(f"  actual  : {rows[:8]}{' ...' if len(rows) > 8 else ''}")
        print(f"  result  : {'PASS' if check(rows) else 'FAIL'}")

    print("\n" + "=" * 78, "\nPART D — RULES R1..R8 (inference patterns)\n" + "=" * 78)
    for rid, name, body in RULES:
        print(f"{rid} {name}\n     {body}")
    print("\n--- Worked example: Ali Raza  ->  Data Scientist (reasoning trace) ---")
    for line in k.analyze("Ali Raza", "Data Scientist")["explanation"]:
        print("  ", line)
    print("\n--- Worked example: Bilal Ahmed  ->  ML Engineer (R5 learning path) ---")
    a = k.analyze("Bilal Ahmed", "ML Engineer")
    print("   missing:", a["missing_mandatory"])
    for i, p in enumerate(a["learning_path"], 1):
        print(f"   {i}. {p['skill']}  ({p['reason']})")
    print("\n--- Worked example: conflicting information (R6) ---")
    for i in k.consistency_issues():
        print("  ", i)


if __name__ == "__main__":
    buf = io.StringIO()
    class Tee:
        def write(self, s): sys.__stdout__.write(s); buf.write(s)
        def flush(self): sys.__stdout__.flush()
    with contextlib.redirect_stdout(Tee()):
        main()
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / "krr_demo_output.txt").write_text(buf.getvalue(), encoding="utf-8")
