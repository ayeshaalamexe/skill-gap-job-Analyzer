"""SPARQL queries Q1-Q8, rules R1-R8 and the matching / skill-gap / learning-path logic."""
from rdflib import Graph, Literal, RDF, RDFS, XSD
from rdflib.namespace import SKOS
from .kb import EX, EDU_RANK, local, get_kb

PFX = (f"PREFIX ex: <{EX}>\nPREFIX rdfs: <{RDFS}>\nPREFIX rdf: <{RDF}>\n"
       f"PREFIX skos: <{SKOS}>\nPREFIX xsd: <{XSD}>\n")

# ------------------------------------------------------------------ rules (documentation + used by the engine)
RULES = [
    ("R1", "Taxonomy transitivity (OWL-RL)", "subSkillOf(x,y) ∧ subSkillOf(y,z) → subSkillOf(x,z)   [owl:TransitiveProperty]"),
    ("R2", "Implied skills", "hasSkill(c,s) ∧ subSkillOf(s,t) → impliedSkill(c,t)   (a PyTorch user implicitly knows Deep Learning and Machine Learning)"),
    ("R3", "Mandatory-skill coverage", "mandatory(j,m) is satisfied for c  ⇔  ∃q: hasSkill(c,q) ∧ (q = m ∨ subSkillOf(q,m))"),
    ("R4", "Experience & education constraints", "years(c) ≥ minYears(j)  ∧  rank(edu(c)) ≥ rank(minEdu(j));  eligible(c,j) ⇔ R3 ∧ R4 hold for all requirements"),
    ("R5", "Learning path", "missing(c,m) ∧ requiresPrerequisite(m,p) ∧ ¬has(c,p) → learn p before m (prerequisites ordered depth-first)"),
    ("R6", "Consistency check", "hasSkill(c,s) ∧ requiresPrerequisite(s,p) ∧ ¬has(c,p) → inconsistentClaim(c,s,p)"),
    ("R7", "Vocabulary grounding of LLM output", "extracted term t → skill s iff label(s) or altLabel(s) normalises to t; otherwise t is reported as unknown, never added"),
    ("R8", "Match score and status", "score = round(100·(0.7·mandatoryCoverage + 0.2·optionalCoverage + 0.1·(expOK + eduOK)/2)); status from eligibility / coverage"),
]

# ------------------------------------------------------------------ SPARQL queries (run on the inferred graph)
QUERIES = {
    "Q1": dict(title="Skills implied by a candidate's stated skills (R2)", params=["CAND"], sparql="""SELECT DISTINCT ?implied_skill WHERE {
  ?c rdfs:label "%CAND%" ; ex:hasSkill ?s .
  ?s ex:subSkillOf ?i . ?i rdfs:label ?implied_skill .
  FILTER NOT EXISTS { ?c ex:hasSkill ?i }
} ORDER BY ?implied_skill"""),
    "Q2": dict(title="Jobs that require a given skill", params=["SKILL"], sparql="""SELECT DISTINCT ?job WHERE {
  ?s rdfs:label "%SKILL%" . ?j ex:requires ?s ; rdfs:label ?job .
} ORDER BY ?job"""),
    "Q3": dict(title="Mandatory skills a candidate is missing for a job (R3)", params=["CAND", "JOB"], sparql="""SELECT ?missing_skill WHERE {
  ?c rdfs:label "%CAND%" . ?j rdfs:label "%JOB%" ; ex:requiresMandatory ?m . ?m rdfs:label ?missing_skill .
  FILTER NOT EXISTS { ?c ex:hasSkill ?q . ?q ex:subSkillOf* ?m }
} ORDER BY ?missing_skill"""),
    "Q4": dict(title="Most demanded skills (number of jobs requiring each)", params=[], sparql="""SELECT ?skill (COUNT(DISTINCT ?j) AS ?jobs) WHERE {
  ?j a ex:Job ; ex:requires ?s . ?s rdfs:label ?skill .
} GROUP BY ?skill ORDER BY DESC(?jobs) ?skill LIMIT 10"""),
    "Q5": dict(title="Candidates whose skills cover all mandatory skills of a job (R3)", params=["JOB"], sparql="""SELECT DISTINCT ?candidate WHERE {
  ?j rdfs:label "%JOB%" . ?c a ex:Candidate ; rdfs:label ?candidate .
  FILTER NOT EXISTS {
    ?j ex:requiresMandatory ?m .
    FILTER NOT EXISTS { ?c ex:hasSkill ?q . ?q ex:subSkillOf* ?m }
  }
} ORDER BY ?candidate"""),
    "Q6": dict(title="Prerequisites of a skill", params=["SKILL"], sparql="""SELECT ?prerequisite WHERE {
  ?s rdfs:label "%SKILL%" ; ex:requiresPrerequisite ?p . ?p rdfs:label ?prerequisite .
} ORDER BY ?prerequisite"""),
    "Q7": dict(title="Inconsistent claims: skill claimed without its prerequisite (R6)", params=[], sparql="""SELECT ?candidate ?claimed_skill ?missing_prerequisite WHERE {
  ?c a ex:Candidate ; rdfs:label ?candidate ; ex:hasSkill ?s .
  ?s rdfs:label ?claimed_skill ; ex:requiresPrerequisite ?p . ?p rdfs:label ?missing_prerequisite .
  FILTER NOT EXISTS { ?c ex:hasSkill ?q . ?q ex:subSkillOf* ?p }
} ORDER BY ?candidate ?claimed_skill ?missing_prerequisite"""),
    "Q8": dict(title="All specialisations of a skill (transitive taxonomy, R1)", params=["SKILL"], sparql="""SELECT ?specialisation WHERE {
  ?m rdfs:label "%SKILL%" . ?s ex:subSkillOf ?m . ?s rdfs:label ?specialisation .
} ORDER BY ?specialisation"""),
}


def _esc(v):
    return str(v).replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ").replace("\r", " ")


class KRR:
    def __init__(self, g=None):
        self.g = g if g is not None else get_kb()[1]

    def clone(self):
        g = Graph()
        for t in self.g: g.add(t)
        for p, n in self.g.namespaces(): g.bind(p, n)
        return KRR(g)

    # ---------------------------------------------------------------- basic access
    def label(self, u):
        v = self.g.value(u, RDFS.label)
        return str(v) if v is not None else str(u).split("#")[-1]

    def _of_type(self, cls):
        return set(self.g.subjects(RDF.type, cls))

    def skill_map(self):
        return {self.label(s): s for s in self._of_type(EX.Skill)}

    def skill_labels(self):
        return sorted(self.skill_map())

    def jobs(self):
        return sorted(((j, self.label(j)) for j in self._of_type(EX.Job)), key=lambda x: x[1])

    def candidates(self):
        return sorted(((c, self.label(c)) for c in self._of_type(EX.Candidate)), key=lambda x: x[1])

    def cand_uri(self, name):
        for u, n in self.candidates():
            if n == name: return u
        raise KeyError(f"unknown candidate: {name}")

    def job_uri(self, title):
        for u, n in self.jobs():
            if n == title: return u
        raise KeyError(f"unknown job: {title}")

    def job_meta(self, j):
        return dict(min_exp=int(self.g.value(j, EX.minYearsExperience) or 0), min_edu=str(self.g.value(j, EX.minEducation) or "None"))

    def run(self, key, **params):
        spec = QUERIES[key]; q = spec["sparql"]
        for p in spec["params"]: q = q.replace(f"%{p}%", _esc(params[p]))
        return [{str(k): str(v) for k, v in row.asdict().items()} for row in self.g.query(PFX + q)]

    # ---------------------------------------------------------------- adding user-provided data (works on a clone)
    def _new_uri(self, label, prefix):
        base, i = EX[prefix + local(label)], 1
        u = base
        while (u, None, None) in self.g: i += 1; u = EX[f"{prefix}{local(label)}{i}"]
        return u

    def add_candidate(self, name, skills, years=0, education="None"):
        c, sm = self._new_uri(name, "Cand_"), self.skill_map()
        self.g.add((c, RDF.type, EX.Candidate)); self.g.add((c, RDFS.label, Literal(name)))
        for s in skills:
            if s in sm: self.g.add((c, EX.hasSkill, sm[s]))
        self.g.add((c, EX.yearsExperience, Literal(int(years or 0), datatype=XSD.integer)))
        self.g.add((c, EX.educationLevel, Literal(education or "None")))
        return c

    def add_job(self, title, mandatory, optional, min_years=0, education="None"):
        j, sm = self._new_uri(title, "Job_"), self.skill_map()
        self.g.add((j, RDF.type, EX.Job)); self.g.add((j, RDFS.label, Literal(title)))
        for kind, lst in ((EX.requiresMandatory, mandatory), (EX.requiresOptional, optional)):
            for s in lst:
                if s in sm:  # the OWL-RL consequences (requires / isRequiredBy) are added by hand for the new job
                    for p, a, b in ((kind, j, sm[s]), (EX.requires, j, sm[s]), (EX.isRequiredBy, sm[s], j)): self.g.add((a, p, b))
        self.g.add((j, EX.minYearsExperience, Literal(int(min_years or 0), datatype=XSD.integer)))
        self.g.add((j, EX.minEducation, Literal(education or "None")))
        return j

    # ---------------------------------------------------------------- rules R1/R2: effective skills
    def _effective(self, c):
        direct = set(self.g.objects(c, EX.hasSkill)); eff = set()
        for s in direct: eff |= set(self.g.transitive_objects(s, EX.subSkillOf))
        return direct, eff

    def effective_skills(self, c):
        direct, eff = self._effective(c)
        return sorted(self.label(s) for s in direct), sorted(self.label(s) for s in eff - direct)

    def _direct_parents(self, s):
        ps = set(self.g.objects(s, EX.subSkillOf)) - {s}
        return sorted((p for p in ps if not any(q != p and (q, EX.subSkillOf, p) in self.g for q in ps)), key=self.label)

    def _chain(self, s, t):
        if s == t: return [s]
        for p in self._direct_parents(s):
            if p == t or (p, EX.subSkillOf, t) in self.g: return [s] + self._chain(p, t)
        return [s]

    def _via(self, direct, m):
        best = None
        for d in sorted(direct, key=self.label):
            if d == m or (d, EX.subSkillOf, m) in self.g:
                ch = self._chain(d, m)
                if best is None or len(ch) < len(best): best = ch
        return best

    # ---------------------------------------------------------------- rule R6: consistency
    def consistency_issues(self, c=None):
        out = []
        for cu, cn in ([(c, self.label(c))] if c is not None else self.candidates()):
            direct, eff = self._effective(cu)
            for s in direct:
                for p in self.g.objects(s, EX.requiresPrerequisite):
                    if p not in eff:
                        out.append(dict(candidate=cn, claimed_skill=self.label(s), missing_prerequisite=self.label(p)))
        return sorted(out, key=lambda d: (d["candidate"], d["claimed_skill"], d["missing_prerequisite"]))

    # ---------------------------------------------------------------- rule R5: learning path
    def learning_path(self, c, missing, job_title):
        _, eff = self._effective(c)
        path, seen = [], set()

        def visit(s, reason):
            if s in seen or s in eff: return
            seen.add(s)
            for p in sorted(self.g.objects(s, EX.requiresPrerequisite), key=self.label):
                visit(p, f"prerequisite of {self.label(s)}")
            path.append(dict(skill=self.label(s), reason=reason))
        for m in sorted(missing, key=self.label):
            visit(m, f"mandatory for {job_title}")
        return path

    # ---------------------------------------------------------------- rules R3/R4/R8: one candidate vs one job
    def assess(self, c, j):
        direct, eff = self._effective(c)
        title, meta = self.label(j), self.job_meta(j)
        years = int(self.g.value(c, EX.yearsExperience) or 0)
        edu = str(self.g.value(c, EX.educationLevel) or "None")
        mand = sorted(self.g.objects(j, EX.requiresMandatory), key=self.label)
        opt = sorted(self.g.objects(j, EX.requiresOptional), key=self.label)
        sat, miss_m, miss_o, trace = [], [], [], [f"Candidate: {self.label(c)}  →  Job: {title}"]
        for kind, lst, miss in (("mandatory", mand, miss_m), ("optional", opt, miss_o)):
            for m in lst:
                via = self._via(direct, m)
                if via:
                    how = "stated directly" if len(via) == 1 else "via " + " ⊑ ".join(self.label(x) for x in via) + "  (R1/R2)"
                    sat.append(dict(skill=self.label(m), kind=kind, via=how))
                    trace.append(f"R3 ✓ {kind:<9} {self.label(m)} — {how}")
                else:
                    miss.append(m); trace.append(f"R3 ✗ {kind:<9} {self.label(m)} — no stated skill covers it")
        exp_ok = years >= meta["min_exp"]; edu_ok = EDU_RANK.get(edu, 0) >= EDU_RANK.get(meta["min_edu"], 0)
        trace.append(f"R4 {'✓' if exp_ok else '✗'} experience: {years} yr(s) vs {meta['min_exp']} required")
        trace.append(f"R4 {'✓' if edu_ok else '✗'} education: {edu} vs {meta['min_edu']} required")
        m_cov = (len(mand) - len(miss_m)) / len(mand) if mand else 1.0
        o_cov = (len(opt) - len(miss_o)) / len(opt) if opt else 1.0
        score = round(100 * (0.7 * m_cov + 0.2 * o_cov + 0.1 * ((exp_ok + edu_ok) / 2)))
        eligible = not miss_m and exp_ok and edu_ok
        status = "Eligible" if eligible else "Skills match, constraint gap" if not miss_m else "Partial match" if m_cov >= 0.5 else "Weak match"
        trace.append(f"R8 score = {score}  →  status: {status}")
        path = self.learning_path(c, miss_m, title)
        if path: trace.append("R5 learning path: " + " → ".join(p["skill"] for p in path))
        issues = self.consistency_issues(c)
        warnings = []
        if not direct: warnings.append("The candidate has no recorded skills.")
        if issues: warnings.append(f"{len(issues)} inconsistent claim(s) (R6): the profile claims skills whose prerequisites are missing.")
        if not exp_ok: warnings.append(f"Experience gap: {meta['min_exp'] - years} more year(s) needed.")
        if not edu_ok: warnings.append(f"Education gap: {meta['min_edu']} required.")
        trace.append("Decision: " + ("ELIGIBLE" if eligible else "NOT ELIGIBLE"))
        return dict(title=title, uri=j, status=status, score=score, eligible=eligible,
                    missing_mandatory=[self.label(m) for m in miss_m], missing_optional=[self.label(m) for m in miss_o],
                    satisfied=sat, experience=dict(ok=exp_ok, required=meta["min_exp"], actual=years),
                    education=dict(ok=edu_ok, required=meta["min_edu"], actual=edu),
                    warnings=warnings, learning_path=path, explanation=trace)

    def rank_jobs(self, c):
        res = [self.assess(c, j) for j, _ in self.jobs()]
        return sorted(res, key=lambda a: (not a["eligible"], -a["score"], a["title"]))

    def analyze(self, cand_name, job_title):
        return self.assess(self.cand_uri(cand_name), self.job_uri(job_title))
