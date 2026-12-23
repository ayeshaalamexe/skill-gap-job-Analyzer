"""Raw (synthetic) domain knowledge: skill taxonomy, jobs and candidates.
All data is invented for this project - no personal data is used."""

# (label, class, subSkillOf parents, prerequisite skills, aliases -> skos:altLabel)
SKILLS = [
    # ---- programming languages
    ("Python", "ProgrammingLanguage", [], [], ["Python3"]),
    ("Java", "ProgrammingLanguage", [], [], []),
    ("JavaScript", "ProgrammingLanguage", [], [], ["JS", "ECMAScript"]),
    ("TypeScript", "ProgrammingLanguage", ["JavaScript"], [], []),
    ("SQL", "ProgrammingLanguage", ["Databases"], [], ["Structured Query Language"]),
    ("C++", "ProgrammingLanguage", [], [], ["CPP"]),
    ("R", "ProgrammingLanguage", [], [], ["R language"]),
    # ---- domains / concepts
    ("Machine Learning", "Domain", [], [], ["ML"]),
    ("Deep Learning", "Domain", ["Machine Learning"], ["Machine Learning", "Python", "Statistics"], ["DL", "Neural Networks"]),
    ("NLP", "Domain", ["Machine Learning"], [], ["Natural Language Processing"]),
    ("Computer Vision", "Domain", ["Machine Learning"], [], []),
    ("Statistics", "Domain", [], [], ["Statistical Analysis", "Stats"]),
    ("Data Analysis", "Domain", [], [], ["Data Analytics"]),
    ("Data Visualization", "Domain", ["Data Analysis"], [], ["Data Visualisation", "Dataviz"]),
    ("Cloud Computing", "Domain", [], [], ["Cloud"]),
    ("DevOps", "Domain", [], [], []),
    ("Web Development", "Domain", [], [], ["Web Dev"]),
    ("Backend Development", "Domain", ["Web Development"], [], ["Back end Development"]),
    ("Frontend Development", "Domain", ["Web Development"], [], ["Front end Development"]),
    ("Databases", "Domain", [], [], ["Database", "DBMS"]),
    # ---- frameworks / libraries
    ("PyTorch", "Framework", ["Deep Learning"], ["Python"], ["Torch"]),
    ("TensorFlow", "Framework", ["Deep Learning"], ["Python"], []),
    ("Scikit-learn", "Framework", ["Machine Learning"], ["Python"], ["sklearn"]),
    ("spaCy", "Framework", ["NLP"], ["Python"], []),
    ("OpenCV", "Framework", ["Computer Vision"], ["Python"], ["cv2"]),
    ("Pandas", "Framework", ["Data Analysis"], ["Python"], []),
    ("NumPy", "Framework", ["Data Analysis"], ["Python"], []),
    ("Flask", "Framework", ["Backend Development"], ["Python"], []),
    ("Django", "Framework", ["Backend Development"], ["Python"], []),
    ("FastAPI", "Framework", ["Backend Development"], ["Python"], []),
    ("React", "Framework", ["Frontend Development"], ["JavaScript"], ["ReactJS", "React.js"]),
    ("Node.js", "Framework", ["Backend Development"], ["JavaScript"], ["NodeJS"]),
    # ---- tools / platforms
    ("Docker", "Tool", ["DevOps"], [], ["Containerization"]),
    ("Kubernetes", "Tool", ["DevOps"], ["Docker"], ["K8s"]),
    ("Git", "Tool", [], [], ["Version Control"]),
    ("AWS", "Tool", ["Cloud Computing"], [], ["Amazon Web Services"]),
    ("Linux", "Tool", [], [], []),
    ("PostgreSQL", "Tool", ["Databases"], [], ["Postgres"]),
    ("MongoDB", "Tool", ["Databases"], [], ["Mongo"]),
    ("Tableau", "Tool", ["Data Visualization"], [], []),
    ("CI/CD", "Tool", ["DevOps"], ["Git"], ["CICD", "Continuous Integration"]),
    ("Terraform", "Tool", ["DevOps"], [], ["Infrastructure as Code", "IaC"]),
    ("Excel", "Tool", [], [], ["MS Excel", "Microsoft Excel"]),
]

# (title, mandatory skills, optional skills, min years of experience, min education)
JOBS = [
    ("Data Scientist", ["Python", "SQL", "Statistics", "Machine Learning"], ["Data Visualization", "Scikit-learn", "Pandas"], 2, "Bachelor"),
    ("ML Engineer", ["Python", "Machine Learning", "Deep Learning", "Docker", "Git"], ["Kubernetes", "AWS", "PyTorch", "TensorFlow"], 3, "Bachelor"),
    ("Backend Developer", ["Python", "Backend Development", "SQL", "Git", "Docker"], ["PostgreSQL", "AWS", "Kubernetes"], 2, "Bachelor"),
    ("Frontend Developer", ["JavaScript", "Frontend Development", "React", "Git"], ["TypeScript", "Node.js"], 1, "Bachelor"),
    ("DevOps Engineer", ["Linux", "Docker", "Kubernetes", "CI/CD", "AWS"], ["Terraform", "Python"], 3, "Bachelor"),
    ("Data Analyst", ["SQL", "Data Analysis", "Data Visualization", "Excel"], ["R", "Tableau", "Statistics"], 1, "Bachelor"),
    ("NLP Engineer", ["Python", "NLP", "Deep Learning", "Git"], ["spaCy", "PyTorch", "Docker"], 2, "Master"),
    ("Computer Vision Engineer", ["Python", "Computer Vision", "Deep Learning", "Linux"], ["OpenCV", "C++", "Docker"], 2, "Master"),
]

# (name, directly stated skills, years of experience, education level)
CANDIDATES = [
    ("Ali Raza", ["Python", "PyTorch", "SQL", "Statistics", "Pandas", "Git", "Docker"], 3, "Master"),
    ("Sara Khan", ["Python", "SQL", "Statistics", "Pandas", "Tableau", "Excel"], 2, "Bachelor"),
    ("Zain Abbas", ["Python", "Django", "SQL", "PostgreSQL", "Git", "Docker", "Linux", "AWS"], 4, "Bachelor"),
    ("Fatima Noor", ["PyTorch", "OpenCV", "Linux", "Git"], 2, "Master"),          # deliberately inconsistent: no Python
    ("Bilal Ahmed", ["Python", "Scikit-learn", "Pandas", "Git"], 1, "Bachelor"),
    ("Hassan Ali", ["JavaScript", "TypeScript", "React", "Node.js", "Git", "Docker"], 3, "Bachelor"),
    ("Ayesha Malik", ["Python", "Linux", "Docker", "Kubernetes", "CI/CD", "Git", "AWS", "Terraform"], 5, "Bachelor"),
    ("Omar Farooq", ["Python", "spaCy", "TensorFlow", "Statistics", "Git"], 2, "Master"),
]
