import csv
import json
import os
import random
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

random.seed(42)
OUT_DIR = "benchmark/sample_cvs"
os.makedirs(OUT_DIR, exist_ok=True)

JDS = [
    {
        "jd_id": "JD-BE-01",
        "title": "Backend Engineer (Node.js / AWS)",
        "min_years_exp": 2,
        "must_have_skills": ["node.js", "express", "postgresql", "rest api", "aws", "docker"],
        "nice_to_have_skills": ["redis", "graphql", "ci/cd", "microservices", "typescript"]
    },
    {
        "jd_id": "JD-FE-02",
        "title": "Frontend Developer (React)",
        "min_years_exp": 1,
        "must_have_skills": ["react", "javascript", "typescript", "html", "css", "tailwind"],
        "nice_to_have_skills": ["next.js", "redux", "jest", "figma", "rest api"]
    },
    {
        "jd_id": "JD-DA-03",
        "title": "Data Analyst",
        "min_years_exp": 2,
        "must_have_skills": ["python", "sql", "power bi", "excel", "pandas", "data visualization"],
        "nice_to_have_skills": ["tableau", "etl", "postgresql", "statistics", "aws"]
    },
    {
        "jd_id": "JD-DEVOPS-04",
        "title": "Cloud & DevOps Engineer",
        "min_years_exp": 2,
        "must_have_skills": ["aws", "docker", "kubernetes", "terraform", "linux", "ci/cd"],
        "nice_to_have_skills": ["python", "prometheus", "grafana", "ansible", "jenkins"]
    }
]

ALIASES = {
    "node.js": ["NodeJS", "Node.js", "Node"],
    "postgresql": ["PostgreSQL", "Postgres", "PSQL"],
    "react": ["React", "ReactJS", "React.js"],
    "javascript": ["JavaScript", "JS", "ES6+"],
    "typescript": ["TypeScript", "TS"],
    "kubernetes": ["Kubernetes", "K8s"],
    "ci/cd": ["CI/CD", "GitHub Actions", "GitLab CI"],
    "python": ["Python", "Python 3"],
    "rest api": ["REST API", "RESTful APIs"]
}

ROLE_EXTRA = ["Git", "Agile", "Scrum", "Jira", "Unit Testing", "MongoDB", "Java", "C++"]

def format_skill(skill, use_alias=False):
    if use_alias and skill in ALIASES:
        return random.choice(ALIASES[skill])
    return skill.title() if len(skill) > 3 else skill.upper()

def draw_one_col_cv(path, name, role_title, years, skills, summary):
    c = canvas.Canvas(path, pagesize=A4)
    w, h = A4
    c.setFont("Helvetica-Bold", 18)
    c.drawString(50, h - 60, name)
    c.setFont("Helvetica", 12)
    c.drawString(50, h - 80, f"Target Role: {role_title} | Email: {name.lower().replace(' ', '.')}@example.com")
    c.line(50, h - 90, w - 50, h - 90)

    c.setFont("Helvetica-Bold", 13)
    c.drawString(50, h - 120, "PROFESSIONAL SUMMARY")
    c.setFont("Helvetica", 11)
    c.drawString(50, h - 140, summary)

    c.setFont("Helvetica-Bold", 13)
    c.drawString(50, h - 180, "WORK EXPERIENCE")
    c.setFont("Helvetica", 11)
    end_year = 2026
    start_year = max(2018, end_year - years)
    c.drawString(50, h - 200, f"Software Engineer ({start_year} - {end_year}) - {years} years of experience")
    c.drawString(50, h - 218, f"- Built and maintained production systems using {', '.join(skills[:4])}.")
    c.drawString(50, h - 236, "- Collaborated in Agile teams to deliver reliable features on schedule.")

    c.setFont("Helvetica-Bold", 13)
    c.drawString(50, h - 280, "TECHNICAL SKILLS")
    c.setFont("Helvetica", 11)
    c.drawString(50, h - 300, ", ".join(skills))

    c.setFont("Helvetica-Bold", 13)
    c.drawString(50, h - 345, "EDUCATION")
    c.setFont("Helvetica", 11)
    c.drawString(50, h - 365, "B.S. in Software Engineering (2020 - 2024)")
    c.save()

def draw_two_col_cv(path, name, role_title, years, skills, summary):
    c = canvas.Canvas(path, pagesize=A4)
    w, h = A4
    c.setFont("Helvetica-Bold", 16)
    c.drawString(40, h - 55, name)
    c.setFont("Helvetica", 10)
    c.drawString(40, h - 72, role_title)
    c.line(210, h - 90, 210, 80)

    # Left column: Skills
    c.setFont("Helvetica-Bold", 11)
    c.drawString(40, h - 110, "SKILLS")
    c.setFont("Helvetica", 10)
    y = h - 130
    for s in skills:
        c.drawString(45, y, f"- {s}")
        y -= 16

    # Right column: Experience & Summary
    c.setFont("Helvetica-Bold", 11)
    c.drawString(225, h - 110, "PROFILE & EXPERIENCE")
    c.setFont("Helvetica", 10)
    c.drawString(225, h - 130, summary[:60])
    c.drawString(225, h - 155, f"Total Experience: {years}+ years")
    c.drawString(225, h - 175, f"Role: {role_title} ({2026 - years} - Present)")
    c.drawString(225, h - 195, "Key stack: " + ", ".join(skills[:3]))
    c.save()

with open("benchmark/jds.json", "w", encoding="utf-8") as f:
    json.dump(JDS, f, indent=2, ensure_ascii=False)

ground_truth = []

for i in range(1, 101):
    cv_id = f"cv_{i:03d}"
    jd = JDS[(i - 1) % len(JDS)]
    is_two_col = i > 70
    # 50% strong match, 50% weak/mismatch
    is_match = (i % 2 == 1)

    if is_match:
        years = jd["min_years_exp"] + random.randint(0, 3)
        chosen_must = random.sample(jd["must_have_skills"], k=len(jd["must_have_skills"]) - random.randint(0, 1))
        chosen_nice = random.sample(jd["nice_to_have_skills"], k=random.randint(2, 3))
        reason = f"Strong match for {jd['jd_id']}: meets {years}y exp and {len(chosen_must)}/{len(jd['must_have_skills'])} must-have skills"
    else:
        years = random.randint(0, max(0, jd["min_years_exp"] - 1))
        other_jd = random.choice([j for j in JDS if j["jd_id"] != jd["jd_id"]])
        chosen_must = random.sample(jd["must_have_skills"], k=random.randint(0, 2))
        chosen_nice = random.sample(other_jd["must_have_skills"], k=3)
        reason = f"Weak match for {jd['jd_id']}: lacks core skills and has only {years}y exp"

    raw_skills = list(dict.fromkeys(chosen_must + chosen_nice + random.sample(ROLE_EXTRA, 2)))
    formatted_skills = [format_skill(s, use_alias=is_two_col) for s in raw_skills]
    name = f"Candidate {i:03d}"
    summary = f"Detail-oriented engineer with {years} years experience delivering software."
    pdf_path = os.path.join(OUT_DIR, f"{cv_id}.pdf")

    if is_two_col:
        draw_two_col_cv(pdf_path, name, jd["title"], years, formatted_skills, summary)
    else:
        draw_one_col_cv(pdf_path, name, jd["title"], years, formatted_skills, summary)

    # Pick 30 labeled pairs: 20 from 1-col (cv_001..020) and 10 from 2-col (cv_071..080)
    if (1 <= i <= 20) or (71 <= i <= 80):
        ground_truth.append({
            "cv_id": f"{cv_id}.pdf",
            "jd_id": jd["jd_id"],
            "expected_label": 1 if is_match else 0,
            "layout": "2-col" if is_two_col else "1-col",
            "reason": reason
        })

# Generate 5 intentionally broken files for DLQ & Alarm testing
broken_files = {
    "cv_101_empty.pdf": b"",
    "cv_102_not_pdf.pdf": b"This is plain text renamed to .pdf, not a valid PDF.",
    "cv_103_truncated.pdf": b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\n%%TRUNCATED",
    "cv_104_corrupt_bytes.pdf": os.urandom(512),
    "cv_105_bad_header.pdf": b"%PDF-9.9\nINVALID_BINARY_STREAM_0000"
}
for fname, data in broken_files.items():
    with open(os.path.join(OUT_DIR, fname), "wb") as f:
        f.write(data)

with open("benchmark/ground_truth.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=["cv_id", "jd_id", "expected_label", "layout", "reason"])
    writer.writeheader()
    writer.writerows(ground_truth)

print("Done! Generated 105 PDFs, benchmark/jds.json, and 30 pairs in benchmark/ground_truth.csv.")