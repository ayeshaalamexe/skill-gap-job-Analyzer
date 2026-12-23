"""28 test cases (normal / edge / conflict / missing / invalid).
Run:  python tests/test_cases.py   -> results/test_results.csv      (also importable: run_all())"""
import csv, os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from rdflib import RDF
from krr.kb import EX, get_kb
from krr.reasoner import KRR
from krr.extractor import Extractor


def run_all():
    asserted, inferred = get_kb()
    k = KRR(inferred); ext = Extractor(k)
    rows = []

    def case(cid, cat, desc, inp, expected, fn):
        try:
            actual, ok = fn()
        except Exception as e:  # a crash is a failed test
            actual, ok = f"EXCEPTION {type(e).__name__}: {e}", False
        rows.append(dict(id=cid, category=cat, description=desc, input=inp, expected=expected, actual=str(actual), passed=bool(ok)))

    col = lambda rs, key: [r[key] for r in rs]
    def elig(name): return [a["title"] for a in k.rank_jobs(k.cand_uri(name)) if a["eligible"]]

    # ---------- normal: OWL-RL inference and the 8 SPARQL queries
    case("T01", "normal", "R1 transitivity: PyTorch ⊑ Machine Learning is inferred, not asserted", "(PyTorch subSkillOf MachineLearning)", "inferred=True, asserted=False",
         lambda: (f"inferred={(EX.PyTorch, EX.subSkillOf, EX.MachineLearning) in inferred}, asserted={(EX.PyTorch, EX.subSkillOf, EX.MachineLearning) in asserted}",
                  (EX.PyTorch, EX.subSkillOf, EX.MachineLearning) in inferred and (EX.PyTorch, EX.subSkillOf, EX.MachineLearning) not in asserted))
    case("T02", "normal", "owl:inverseOf: Python isRequiredBy Data Scientist", "(Python isRequiredBy DataScientist)", "inferred=True, asserted=False",
         lambda: (f"inferred={(EX.Python, EX.isRequiredBy, EX.DataScientist) in inferred}", (EX.Python, EX.isRequiredBy, EX.DataScientist) in inferred and (EX.Python, EX.isRequiredBy, EX.DataScientist) not in asserted))
    case("T03", "normal", "rdfs:subPropertyOf: requiresMandatory ⊑ requires", "(DataScientist requires Python)", "inferred=True, asserted=False",
         lambda: (f"inferred={(EX.DataScientist, EX.requires, EX.Python) in inferred}", (EX.DataScientist, EX.requires, EX.Python) in inferred and (EX.DataScientist, EX.requires, EX.Python) not in asserted))
    case("T04", "normal", "Q1 implied skills of Ali Raza", "Q1(CAND=Ali Raza)", "contains Machine Learning and Deep Learning",
         lambda: (col(k.run("Q1", CAND="Ali Raza"), "implied_skill"), {"Machine Learning", "Deep Learning"} <= set(col(k.run("Q1", CAND="Ali Raza"), "implied_skill"))))
    case("T05", "normal", "Q2 jobs requiring Docker", "Q2(SKILL=Docker)", "5 jobs",
         lambda: (len(k.run("Q2", SKILL="Docker")), len(k.run("Q2", SKILL="Docker")) == 5))
    case("T06", "normal", "Q3 Sara Khan's missing mandatory skills for Data Scientist", "Q3(Sara Khan, Data Scientist)", "['Machine Learning']",
         lambda: (col(k.run("Q3", CAND="Sara Khan", JOB="Data Scientist"), "missing_skill"), col(k.run("Q3", CAND="Sara Khan", JOB="Data Scientist"), "missing_skill") == ["Machine Learning"]))
    case("T07", "normal", "Q4 most demanded skill", "Q4()", "Python first with 6 jobs",
         lambda: (k.run("Q4")[0], k.run("Q4")[0] == {"skill": "Python", "jobs": "6"}))
    case("T08", "normal", "Q5 candidates covering Backend Developer's mandatory skills", "Q5(JOB=Backend Developer)", "['Zain Abbas']",
         lambda: (col(k.run("Q5", JOB="Backend Developer"), "candidate"), col(k.run("Q5", JOB="Backend Developer"), "candidate") == ["Zain Abbas"]))
    case("T09", "normal", "Q6 prerequisites of Deep Learning", "Q6(SKILL=Deep Learning)", "['Machine Learning','Python','Statistics']",
         lambda: (col(k.run("Q6", SKILL="Deep Learning"), "prerequisite"), col(k.run("Q6", SKILL="Deep Learning"), "prerequisite") == ["Machine Learning", "Python", "Statistics"]))
    case("T10", "normal", "Q8 specialisations of Machine Learning (transitive)", "Q8(SKILL=Machine Learning)", "contains PyTorch, NLP, spaCy",
         lambda: (col(k.run("Q8", SKILL="Machine Learning"), "specialisation"), {"PyTorch", "NLP", "spaCy"} <= set(col(k.run("Q8", SKILL="Machine Learning"), "specialisation"))))
    # ---------- normal / edge: matching rules R3, R4, R5, R8
    case("T11", "normal", "R3+R4: Ali Raza is eligible for Data Scientist and ML Engineer", "eligible_jobs(Ali Raza)", "['Data Scientist','ML Engineer']",
         lambda: (sorted(elig("Ali Raza")), sorted(elig("Ali Raza")) == ["Data Scientist", "ML Engineer"]))
    case("T12", "normal", "R3: Sara Khan is not eligible for Data Scientist (missing Machine Learning)", "analyze(Sara Khan, Data Scientist)", "eligible=False, missing=['Machine Learning']",
         lambda: (lambda a: (f"eligible={a['eligible']}, missing={a['missing_mandatory']}", not a["eligible"] and a["missing_mandatory"] == ["Machine Learning"]))(k.analyze("Sara Khan", "Data Scientist")))
    case("T13", "normal", "R5 learning path puts prerequisite Statistics before Deep Learning", "analyze(Bilal Ahmed, ML Engineer).learning_path", "Statistics, Deep Learning, Docker",
         lambda: (lambda p: (p, p == ["Statistics", "Deep Learning", "Docker"]))([x["skill"] for x in k.analyze("Bilal Ahmed", "ML Engineer")["learning_path"]]))
    case("T14", "edge", "R4 experience gap: Bilal has 1 year, ML Engineer needs 3", "analyze(Bilal Ahmed, ML Engineer).experience", "ok=False, required=3",
         lambda: (lambda e: (e, not e["ok"] and e["required"] == 3))(k.analyze("Bilal Ahmed", "ML Engineer")["experience"]))
    case("T15", "edge", "R4 education gap: Hassan (Bachelor) vs NLP Engineer (Master)", "analyze(Hassan Ali, NLP Engineer).education", "ok=False, required=Master",
         lambda: (lambda e: (e, not e["ok"] and e["required"] == "Master"))(k.analyze("Hassan Ali", "NLP Engineer")["education"]))
    case("T16", "normal", "Ayesha Malik is eligible for DevOps Engineer", "eligible_jobs(Ayesha Malik)", "['DevOps Engineer']",
         lambda: (elig("Ayesha Malik"), elig("Ayesha Malik") == ["DevOps Engineer"]))
    case("T17", "normal", "Ranking puts eligible jobs first", "rank_jobs(Ali Raza)", "first two are eligible, third is not",
         lambda: (lambda r: ([a["eligible"] for a in r[:3]], [a["eligible"] for a in r[:3]] == [True, True, False]))(k.rank_jobs(k.cand_uri("Ali Raza"))))
    case("T18", "edge", "R8 score stays within 0..100 for all 64 candidate-job pairs", "all pairs", "min>=0 and max<=100",
         lambda: (lambda s: (f"min={min(s)}, max={max(s)}", min(s) >= 0 and max(s) <= 100))([a["score"] for c, _ in k.candidates() for a in k.rank_jobs(c)]))
    # ---------- conflicting information (R6)
    case("T19", "conflict", "R6 flags Fatima Noor: PyTorch and OpenCV claimed without Python", "consistency_issues()", "2 issues, both for Fatima Noor",
         lambda: (lambda i: (i, len(i) == 2 and {x["candidate"] for x in i} == {"Fatima Noor"} and {x["claimed_skill"] for x in i} == {"PyTorch", "OpenCV"}))(k.consistency_issues()))
    case("T20", "conflict", "R6 raises no issue for the 7 consistent candidates", "consistency_issues() minus Fatima", "[]",
         lambda: (lambda i: (i, i == []))([x for x in k.consistency_issues() if x["candidate"] != "Fatima Noor"]))
    case("T21", "conflict", "SPARQL Q7 and the Python implementation of R6 agree", "Q7() vs consistency_issues()", "identical rows",
         lambda: (lambda a, b: (f"{len(a)} vs {len(b)} rows", a == b))(sorted(map(tuple, (list(r.values()) for r in k.run("Q7")))), sorted(map(tuple, (list(r.values()) for r in k.consistency_issues())))))
    # ---------- missing information
    def empty_cand():
        kk = k.clone(); c = kk.add_candidate("Empty", [], 0, "None"); r = kk.rank_jobs(c)
        return f"eligible={sum(a['eligible'] for a in r)}, all mandatory missing={all(a['missing_mandatory'] for a in r)}", sum(a["eligible"] for a in r) == 0 and all(a["missing_mandatory"] for a in r) and "The candidate has no recorded skills." in r[0]["warnings"]
    case("T22", "missing", "A candidate with no skills gets no eligible job and a warning", "add_candidate('Empty', [])", "0 eligible jobs, warning shown", empty_cand)
    case("T23", "missing", "Unknown skills (Rust, Haskell) are reported, never added to the ontology", "extract_cv('Skills: Python, Rust, Haskell.')", "skills=['Python'], unknown=['Rust','Haskell']",
         lambda: (lambda r: (f"skills={r['skills']}, unknown={r['unknown']}", r["skills"] == ["Python"] and r["unknown"] == ["Rust", "Haskell"]))(ext.extract_cv("Skills: Python, Rust, Haskell.")))
    case("T24", "missing", "A job description with no known skill yields no mandatory skills", "extract_jd('We need a friendly team player.')", "mandatory=[]",
         lambda: (lambda r: (r["mandatory"], r["mandatory"] == []))(ext.extract_jd("We need a friendly team player.")))
    case("T25", "missing", "Negation: 'I have not worked with Docker' does not yield Docker", "extract_cv('Skills: Python. I have not worked with Docker.')", "['Python']",
         lambda: (lambda r: (r["skills"], r["skills"] == ["Python"]))(ext.extract_cv("Skills: Python. I have not worked with Docker.")))
    # ---------- invalid input
    case("T26", "invalid", "Empty CV text does not crash the extractor", "extract_cv('')", "skills=[], years=0",
         lambda: (lambda r: (f"skills={r['skills']}, years={r['years']}", r["skills"] == [] and r["years"] == 0))(ext.extract_cv("")))
    case("T27", "invalid", "Unknown candidate name returns an empty result set", "Q1(CAND='Nobody')", "[]",
         lambda: (k.run("Q1", CAND="Nobody"), k.run("Q1", CAND="Nobody") == []))
    case("T28", "invalid", "Quote/SPARQL injection in a parameter is escaped; LLM provider without key falls back to the lexicon",
         "Q1(CAND='x\" } UNION { ?s ?p ?o } #'); Extractor('claude', no key)", "[] and provider='lexicon' with warning",
         lambda: _t28(k))
    return rows


def _t28(k):
    saved = os.environ.pop("ANTHROPIC_API_KEY", None)
    try:
        inj = k.run("Q1", CAND='x" } UNION { ?s ?p ?o } #')
        r = Extractor(k, "claude").extract_cv("Skills: Python.")
    finally:
        if saved: os.environ["ANTHROPIC_API_KEY"] = saved
    return f"injection rows={len(inj)}, provider={r['provider']}, warning={'warning' in r}", inj == [] and r["provider"] == "lexicon" and "warning" in r and r["skills"] == ["Python"]


if __name__ == "__main__":
    rows = run_all()
    out = ROOT / "results"; out.mkdir(exist_ok=True)
    with open(out / "test_results.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    for r in rows: print(f"{r['id']} [{r['category']:<8}] {'PASS' if r['passed'] else 'FAIL'}  {r['description']}")
    n = sum(r["passed"] for r in rows); print(f"\n{n}/{len(rows)} tests passed -> results/test_results.csv")
    sys.exit(0 if n == len(rows) else 1)
