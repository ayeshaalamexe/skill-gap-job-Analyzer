"""Skill Gap Job Analyzer - Streamlit UI. Run:  streamlit run app.py"""
import pandas as pd
import streamlit as st
from krr.reasoner import KRR, QUERIES, RULES
from krr.extractor import Extractor

st.set_page_config(page_title="Skill Gap Job Analyzer", layout="wide")
st.title("Skill Gap Job Analyzer")

SAMPLE_CV = ("Sana Iqbal - Bachelor's in Computer Science. 2 years of experience in applied data science. "
             "Skills: Python, sklearn, Pandas, SQL and statistics. I have not worked with Docker.")


@st.cache_resource(show_spinner="Building the knowledge graph and running the OWL-RL reasoner ...")
def get_base():
    return KRR()


BASE = get_base()

with st.sidebar:
    st.header("Skill extraction")
    provider = "claude" if st.selectbox("Engine", ["Lexicon (offline)", "Claude (API)"]).startswith("Claude") else "lexicon"
    api_key = st.text_input("API key", type="password") if provider == "claude" else None
    st.caption("Extracted skills are checked against the ontology (rule R7); unknown terms are reported, never added.")

tab1, tab2 = st.tabs(["Match & Skill Gap", "Rules & Queries"])

# ------------------------------------------------------------------ tab 1: match and skill gap
with tab1:
    source = st.radio("Candidate", ["Knowledge-base candidate", "Paste CV text"], horizontal=True)
    if source == "Paste CV text":
        cv_text = st.text_area("CV text", SAMPLE_CV, height=120)
    else:
        name = st.selectbox("Name", [n for _, n in BASE.candidates()])

    if st.button("Analyze match & skill gap"):
        krr = BASE.clone()                      # work on a copy: the shared knowledge base never changes
        if source == "Paste CV text":
            cv = Extractor(krr, provider, api_key).extract_cv(cv_text)
            cand = krr.add_candidate("Pasted CV", cv["skills"], cv["years"], cv["education"])
            st.session_state["cv"] = cv
        else:
            cand = krr.cand_uri(name)
            st.session_state["cv"] = None
        direct, implied = krr.effective_skills(cand)
        st.session_state["res"] = dict(name=krr.label(cand), direct=direct, implied=implied,
                                       issues=krr.consistency_issues(cand), ranking=krr.rank_jobs(cand))

    res = st.session_state.get("res")
    if res:
        cv = st.session_state.get("cv")
        if cv:
            st.write(f"Extracted from the CV ({cv['provider']}): {', '.join(cv['skills']) or 'no skills'}; "
                     f"{cv['years']} years; education: {cv['education']}")
            if cv.get("warning"): st.warning(cv["warning"])
            if cv["unknown"]: st.warning("Not in the ontology (ignored): " + ", ".join(cv["unknown"]))
        st.markdown(f"**{res['name']}**")
        st.write("Stated skills: " + (", ".join(res["direct"]) or "none"))
        st.write("Implied by the taxonomy (R2): " + (", ".join(res["implied"]) or "none"))
        for i in res["issues"]:
            st.warning(f"Inconsistent claim (R6): {i['claimed_skill']} is claimed without its prerequisite {i['missing_prerequisite']}.")

        rank = res["ranking"]
        st.subheader("Ranked job matches")
        st.dataframe(pd.DataFrame([dict(Job=a["title"], Status=a["status"], Score=a["score"], Eligible="Yes" if a["eligible"] else "No",
                                        Missing=", ".join(a["missing_mandatory"]) or "-") for a in rank]), hide_index=True)

        st.subheader("Skill-gap detail")
        job = st.selectbox("Job", [a["title"] for a in rank])
        a = next(x for x in rank if x["title"] == job)
        st.write("Missing mandatory skills: " + (", ".join(a["missing_mandatory"]) or "none"))
        for w in a["warnings"]: st.info(w)
        st.write("Learning path (R5): " + (" -> ".join(p["skill"] for p in a["learning_path"]) or "no gap"))
        with st.expander("Reasoning trace (which rule fired)"):
            st.code("\n".join(a["explanation"]), language=None)

# ------------------------------------------------------------------ tab 2: rules and the eight queries
with tab2:
    st.subheader("Rules R1-R8")
    st.dataframe(pd.DataFrame(RULES, columns=["ID", "Rule", "Logic"]), hide_index=True)
    st.subheader("Queries Q1-Q8")
    skills = BASE.skill_labels()
    c1, c2, c3 = st.columns(3)
    values = dict(CAND=c1.selectbox("Candidate", [n for _, n in BASE.candidates()]), JOB=c2.selectbox("Job", [n for _, n in BASE.jobs()]),
                  SKILL=c3.selectbox("Skill", skills, index=skills.index("Deep Learning")))
    for key, spec in QUERIES.items():
        with st.expander(f"{key} - {spec['title']}"):
            st.code(spec["sparql"], language="sparql")
            out = BASE.run(key, **{p: values[p] for p in spec["params"]})
            if out:
                st.dataframe(pd.DataFrame(out), hide_index=True)
            else:
                st.info("No results.")
