"""Evaluation against data/gold.json: extraction F1, matching accuracy, missing-skill accuracy.
Run:  python -m krr.evaluate [--provider lexicon|claude] [--model NAME]"""
import argparse, json
from pathlib import Path
from .kb import ROOT
from .reasoner import KRR
from .extractor import Extractor


def _prf(pairs):
    tp = sum(len(set(g) & set(p)) for g, p in pairs); fp = sum(len(set(p) - set(g)) for g, p in pairs); fn = sum(len(set(g) - set(p)) for g, p in pairs)
    pr = tp / (tp + fp) if tp + fp else 1.0; rc = tp / (tp + fn) if tp + fn else 1.0
    return dict(precision=round(pr, 3), recall=round(rc, 3), f1=round(2 * pr * rc / (pr + rc), 3) if pr + rc else 0.0, n=len(pairs))


def run_eval(provider="lexicon", api_key=None, model=None):
    gold = json.loads((ROOT / "data" / "gold.json").read_text(encoding="utf-8"))
    base = KRR(); ext = Extractor(base, provider, api_key, model); warnings = []

    def grab(res):
        if res.get("warning") and res["warning"] not in warnings: warnings.append(res["warning"])
        return res
    cv = [grab(ext.extract_cv(x["text"])) for x in gold["cv"]]
    hard = [grab(ext.extract_cv(x["text"])) for x in gold["cv_hard"]]
    jd = [grab(ext.extract_jd(x["text"])) for x in gold["jd"]]
    extraction = dict(cv_skills=_prf([(g["skills"], p["skills"]) for g, p in zip(gold["cv"], cv)]),
                      cv_skills_hard=_prf([(g["skills"], p["skills"]) for g, p in zip(gold["cv_hard"], hard)]),
                      jd_mandatory=_prf([(g["mandatory"], p["mandatory"]) for g, p in zip(gold["jd"], jd)]),
                      jd_optional=_prf([(g["optional"], p["optional"]) for g, p in zip(gold["jd"], jd)]))

    titles = [t for _, t in base.jobs()]
    m_ok = m_e2e = m_n = 0; e2e = {}
    for g, p in zip(gold["cv"], cv):                       # end-to-end: extracted CV -> reasoner
        k = base.clone(); c = k.add_candidate(g["candidate"], p["skills"], p["years"], p["education"]); e2e[g["candidate"]] = (k, c)
    for name, elig in gold["eligible"].items():
        kb_rank = {a["title"]: a["eligible"] for a in base.rank_jobs(base.cand_uri(name))}
        k, c = e2e[name]; e_rank = {a["title"]: a["eligible"] for a in k.rank_jobs(c)}
        for t in titles:
            m_n += 1; m_ok += kb_rank[t] == (t in elig); m_e2e += e_rank[t] == (t in elig)
    miss_rows, s_ok, s_e2e = [], 0, 0
    for case in gold["missing"]:
        r1 = sorted(base.analyze(case["candidate"], case["job"])["missing_mandatory"])
        k, c = e2e[case["candidate"]]; r2 = sorted(k.assess(c, k.job_uri(case["job"]))["missing_mandatory"])
        g = sorted(case["missing"]); s_ok += r1 == g; s_e2e += r2 == g
        miss_rows.append(dict(candidate=case["candidate"], job=case["job"], gold=", ".join(g), reasoner=", ".join(r1), end_to_end=", ".join(r2), correct_kb=r1 == g, correct_e2e=r2 == g))
    n = len(gold["missing"])
    return dict(provider=provider, model=model or "default", warnings=warnings, extraction=extraction,
                matching=dict(pairs=m_n, reasoner_accuracy=round(m_ok / m_n, 3), end_to_end_accuracy=round(m_e2e / m_n, 3)),
                missing_skill=dict(cases=n, reasoner_accuracy=round(s_ok / n, 3), end_to_end_accuracy=round(s_e2e / n, 3)),
                details=dict(cv_hard=[dict(id=g["id"], text=g["text"], gold=", ".join(g["skills"]), predicted=", ".join(p["skills"]),
                                           missed=", ".join(sorted(set(g["skills"]) - set(p["skills"]))), spurious=", ".join(sorted(set(p["skills"]) - set(g["skills"]))),
                                           unknown=", ".join(p.get("unknown", []))) for g, p in zip(gold["cv_hard"], hard)],
                             missing=miss_rows))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--provider", default="lexicon", choices=["lexicon", "claude"]); ap.add_argument("--model")
    a = ap.parse_args(); res = run_eval(a.provider, None, a.model)
    out = ROOT / "results"; out.mkdir(exist_ok=True)
    (out / f"evaluation_{a.provider}.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    for w in res["warnings"]: print("WARNING:", w)
    print(json.dumps({k: res[k] for k in ("provider", "extraction", "matching", "missing_skill")}, indent=2))
    for r in res["details"]["cv_hard"]: print(r["id"], "missed:", r["missed"] or "-", "| spurious:", r["spurious"] or "-", "| unknown:", r["unknown"] or "-")
