"""Skill extraction from CV / job-description text.
Engines: offline lexicon (default) or an LLM (Claude). Every extracted term is grounded
to the ontology vocabulary (rule R7): unknown terms are reported, never silently added."""
import json, os, re
import requests
from rdflib.namespace import SKOS
from .kb import EX

DEFAULT_MODELS = {"claude": "claude-haiku-5-5"}
NUMS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
NEG = {"not", "never", "no", "without", "lack", "lacking", "lacks", "haven't", "hasn't", "don't", "didn't", "isn't", "cannot", "can't"}
OPT_CUE = re.compile(r"\b(preferred|nice to have|optional|bonus|a plus|desirable)\b", re.I)
LIST_HEAD = re.compile(r"(skills?|requirements?|preferred|nice to have|tech stack|technologies|proficient in|experience with)\s*$", re.I)


def prep(text):
    return re.sub(r"\s+", " ", text.replace("’", "'").replace("-", " ")).strip()


def education_of(text):
    t = text.lower()
    if re.search(r"ph\.?\s?d|doctorate", t): return "PhD"
    if re.search(r"\bmaster|\bmsc\b|\bm\.?s\.? ", t): return "Master"
    if re.search(r"\bbachelor|\bbsc\b|\bb\.?s\.? |undergraduate", t): return "Bachelor"
    return "None"


def years_of(text):
    m = re.search(r"(\d+)\s*\+?\s*(?:years?|yrs?)\b", text, re.I) or re.search(r"\b(" + "|".join(NUMS) + r")\s+years?\b", text, re.I)
    if not m: return 0
    g = m.group(1).lower()
    return int(g) if g.isdigit() else NUMS[g]


class Extractor:
    def __init__(self, krr, provider="lexicon", api_key=None, model=None):
        self.krr, self.provider = krr, provider
        self.api_key = api_key or (os.environ.get("ANTHROPIC_API_KEY", "") if provider == "claude" else "")
        self.model = model or DEFAULT_MODELS.get(provider)
        self.alias, self.short = {}, {}          # normalised alias -> label ; short aliases (<=2 chars) are case-sensitive
        for s in krr._of_type(EX.Skill):
            lab = krr.label(s)
            for a in [lab] + [str(x) for x in krr.g.objects(s, SKOS.altLabel)]:
                (self.short if len(a) <= 2 else self.alias)[prep(a) if len(a) <= 2 else prep(a).lower()] = lab
        self.vocab = sorted(krr.skill_labels())

    # ------------------------------------------------------------ R7: grounding
    def normalise(self, term):
        t = prep(term)
        return self.alias.get(t.lower()) or self.short.get(t)

    def find(self, sentence):
        """-> [(label, start, end, negated)] in order of appearance (longest alias wins)."""
        s, low, taken, hits = prep(sentence), prep(sentence).lower(), [], []
        cands = [(a, l, False) for a, l in self.alias.items()] + [(a, l, True) for a, l in self.short.items()]
        for a, lab, cs in sorted(cands, key=lambda x: -len(x[0])):
            hay = s if cs else low
            for m in re.finditer(r"(?<![A-Za-z0-9+#.&])" + re.escape(a) + r"(?![A-Za-z0-9+#&])", hay):
                if any(m.start() < e and m.end() > b for b, e in taken): continue
                taken.append((m.start(), m.end()))
                clause = re.split(r"[,:]", low[:m.start()])[-1]
                neg = any(tok in NEG for tok in re.findall(r"[a-z']+", clause)[-6:])
                hits.append((lab, m.start(), m.end(), neg))
        return sorted(hits, key=lambda h: h[1])

    def _unknown(self, text):
        out = []
        for sent in re.split(r"(?<=[.;!?])\s+|\n+", text):
            if ":" in sent and LIST_HEAD.search(sent.split(":", 1)[0]):
                for item in re.split(r",|;|\band\b", sent.split(":", 1)[1]):
                    item = item.strip(" .")
                    if item and len(item.split()) <= 4 and not self.find(item) and not NEG & set(item.lower().split()):
                        out.append(item)
        return list(dict.fromkeys(out))

    # ------------------------------------------------------------ lexicon engine
    def _lex_cv(self, text):
        skills = []
        for sent in re.split(r"(?<=[.;!?])\s+|\n+", text):
            skills += [l for l, _, _, neg in self.find(sent) if not neg]
        return dict(skills=list(dict.fromkeys(skills)), years=years_of(text), education=education_of(text), unknown=self._unknown(text))

    def _lex_jd(self, text):
        mand, opt = [], []
        for sent in re.split(r"(?<=[.;!?])\s+|\n+", text):
            cue = OPT_CUE.search(sent)
            for part, bucket in ((sent[:cue.start()] if cue else sent, mand), (sent[cue.start():] if cue else "", opt)):
                bucket += [l for l, _, _, neg in self.find(part) if not neg]
        mand = list(dict.fromkeys(mand)); opt = [o for o in dict.fromkeys(opt) if o not in mand]
        return dict(mandatory=mand, optional=opt, min_years=years_of(text), education=education_of(text), unknown=self._unknown(text))

    # ------------------------------------------------------------ LLM engine
    def _prompt(self, text, kind):
        schema = ('{"skills": [str], "years": int, "education": "None|Bachelor|Master|PhD"}' if kind == "cv" else
                  '{"mandatory": [str], "optional": [str], "min_years": int, "education": "None|Bachelor|Master|PhD"}')
        return (f"Extract information from the following {'CV' if kind == 'cv' else 'job description'}.\n"
                f"Known skill vocabulary: {', '.join(self.vocab)}.\n"
                "Use the vocabulary names when a skill matches; otherwise copy the term as written. "
                "Ignore skills the text says the person lacks or has not used. "
                f"Answer with ONLY a JSON object of the form {schema}.\n\nTEXT:\n{text}")

    def _call(self, prompt):
        r = requests.post("https://api.anthropic.com/v1/messages", timeout=40,
                          headers={"x-api-key": self.api_key, "anthropic-version": "2023-06-01", "content-type": "application/json"},
                          json={"model": self.model, "max_tokens": 800, "temperature": 0, "messages": [{"role": "user", "content": prompt}]})
        r.raise_for_status(); return r.json()["content"][0]["text"]

    def _ground(self, terms):
        known, unknown = [], []
        for t in terms or []:
            lab = self.normalise(str(t))
            (known if lab else unknown).append(lab or str(t))
        return list(dict.fromkeys(known)), list(dict.fromkeys(unknown))

    def _llm(self, text, kind):
        raw = self._call(self._prompt(text, kind))
        data = json.loads(raw[raw.index("{"): raw.rindex("}") + 1])
        edu = data.get("education") if data.get("education") in ("None", "Bachelor", "Master", "PhD") else "None"
        if kind == "cv":
            sk, unk = self._ground(data.get("skills"))
            return dict(skills=sk, years=int(data.get("years") or 0), education=edu, unknown=unk)
        m, u1 = self._ground(data.get("mandatory")); o, u2 = self._ground(data.get("optional"))
        return dict(mandatory=m, optional=[x for x in o if x not in m], min_years=int(data.get("min_years") or 0), education=edu, unknown=list(dict.fromkeys(u1 + u2)))

    # ------------------------------------------------------------ public API
    def _extract(self, text, kind):
        text = text or ""
        res, warning, used = None, None, self.provider
        if self.provider == "claude" and text.strip():
            try:
                if not self.api_key: raise RuntimeError("no API key provided")
                res = self._llm(text, kind)
            except Exception as e:
                warning = f"LLM extraction failed ({type(e).__name__}: {e}); fell back to the offline lexicon."
        if res is None:
            used = "lexicon"; res = self._lex_cv(text) if kind == "cv" else self._lex_jd(text)
        res.update(provider=used)
        if warning: res["warning"] = warning
        return res

    def extract_cv(self, text): return self._extract(text, "cv")
    def extract_jd(self, text): return self._extract(text, "jd")

