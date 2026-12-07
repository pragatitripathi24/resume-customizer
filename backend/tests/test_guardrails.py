"""Guardrail and scoring tests. Scores come from keyword overlap, not a fixed value."""

from app.schemas.resume import (
    CustomizedResume,
    KeywordAnalysis,
    ProjectItem,
    TechnicalSkills,
    WorkExperienceItem,
)
from app.services.guardrails import apply_guardrails, metrics_supported
from app.services.scoring import build_keyword_analysis, compute_match_score

SOURCE = """Ada Lovelace
ada@example.com

Software engineer focused on Python APIs and React interfaces.

Analytical Engines — Software Engineer
2019 - Present
- Built a Python API used by 12 internal teams.
- Improved page load by 30% with React.

Skills: Python, React, PostgreSQL, Docker

Difference Engine
Built an analytics dashboard with Python and PostgreSQL.

University of London — BSc Mathematics
2015 - 2019

AWS Cloud Practitioner
"""

JOB = (
    "We are hiring a software engineer with Python, React, PostgreSQL, and Docker experience. "
    "The role also requires Kubernetes, GraphQL, and TypeScript for a customer analytics platform."
)


def test_guardrails_drop_invented_employer_skill_and_metric():
    proposed = CustomizedResume(
        professional_summary="Engineer who improved performance by 30% and later increased revenue by 80%.",
        technical_skills=TechnicalSkills(backend=["Python", "Haskell"], frontend=["React"], tools=["Docker"]),
        work_experience=[
            WorkExperienceItem(
                company="Analytical Engines",
                title="Software Engineer",
                start_date="2019",
                end_date="Present",
                bullets=[
                    "Built a Python API used by 12 internal teams.",
                    "Won a Nobel prize in 1999.",
                ],
            ),
            WorkExperienceItem(company="Invented Labs", title="CTO", bullets=["Led 40 people."]),
        ],
        projects=[ProjectItem(name="Difference Engine", technologies=["Python", "COBOL"], description="Dashboard.")],
        keyword_analysis=KeywordAnalysis(
            matched_keywords=["Python", "React", "Blockchain"],
            missing_keywords=["Kubernetes", "GraphQL"],
            suggested_keywords=["Kubernetes", "Made Up Skill"],
        ),
        match_score=99,
        improvement_suggestions=["Quantify the API work that is already listed."],
    )

    result = apply_guardrails(proposed, SOURCE, JOB)
    assert "80%" not in result.professional_summary
    assert "30%" in result.professional_summary
    assert result.technical_skills.backend == ["Python"]
    assert "Haskell" not in result.technical_skills.backend
    assert len(result.work_experience) == 1
    assert "Nobel" not in " ".join(result.work_experience[0].bullets)
    assert result.projects[0].technologies == ["Python"]
    assert "Blockchain" not in result.keyword_analysis.matched_keywords
    assert "Kubernetes" in result.keyword_analysis.missing_keywords
    assert result.match_score != 99
    assert result.contact.email == "ada@example.com"
    assert result.contact.name == "Ada Lovelace"
    assert result.contact.location == ""


def test_match_score_changes_with_overlap():
    aligned = build_keyword_analysis(SOURCE, JOB, None)
    unrelated = build_keyword_analysis(
        "Chef with pastry experience at a bakery.",
        JOB,
        None,
    )
    assert compute_match_score(aligned) > compute_match_score(unrelated)
    assert 0 <= compute_match_score(unrelated) <= 100


def test_single_digits_are_not_treated_as_invented_metrics():
    assert metrics_supported("Led a team of 4 engineers.", "Led a team of engineers.")
    assert not metrics_supported("Improved throughput by 40%.", "Improved throughput.")
