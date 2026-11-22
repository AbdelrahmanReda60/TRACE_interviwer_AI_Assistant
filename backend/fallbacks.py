"""
TRACE — Deterministic Fallback Evidence Repository
Provides verified ground-truth fallback evaluations for the 6 synthetic candidates
against the 5 job requirements. Used when Gemini is unavailable, when a model response
fails citation verification, or when the user explicitly triggers a fallback safeguard.
All excerpts match the raw synthetic CV text verbatim.
"""

from __future__ import annotations
from typing import Dict, Tuple, Optional
from backend.models import EvidenceResult, EvidenceStatus

# Approved generic fallback notice when an unresolvable error occurs
APPROVED_FALLBACK_TEXT = (
    "I couldn’t verify an answer from the selected CV and confirmed job requirements. "
    "I won’t guess. Review the source text, try again, or hand this item to the human interviewer."
)

# Canonical ground-truth evaluations for (candidate_id, requirement_id)
# Every excerpt matches candidate CV text in data/synthetic_data.json verbatim
FALLBACK_EVALUATIONS: Dict[Tuple[str, str], dict] = {
    # -------------------------------------------------------------------------
    # C-01: Amira Hassan
    # -------------------------------------------------------------------------
    ("C-01", "req-python"): {
        "status": EvidenceStatus.FOUND,
        "excerpt": "Built and maintained Python scripts for automated data extraction from vendor APIs, processing approximately 12,000 records daily",
        "source_location": "Experience · p.1",
        "explanation": "The CV documents professional experience writing Python scripts for automated data extraction and validation at DataFlow Ltd.",
        "suggested_question": "Could you walk through how you structured your Python script to validate data against warehouse databases?",
        "source_label": "Safe Fallback",
    },
    ("C-01", "req-teamwork"): {
        "status": EvidenceStatus.FOUND,
        "excerpt": "Participated in weekly team stand-ups and contributed to sprint planning sessions",
        "source_location": "Experience · p.1",
        "explanation": "The candidate reports direct participation in weekly agile stand-ups and sprint planning within an engineering team.",
        "suggested_question": "How did your team resolve conflicting priorities during sprint planning at DataFlow?",
        "source_label": "Safe Fallback",
    },
    ("C-01", "req-testing"): {
        "status": EvidenceStatus.FOUND,
        "excerpt": "Developed a comprehensive unit test suite using pytest covering 85% of the data pipeline codebase, reducing production bugs by 40%",
        "source_location": "Experience · p.1",
        "explanation": "The CV provides clear evidence of implementing unit and integration tests using pytest in a professional environment.",
        "suggested_question": "What criteria did you use to design test cases and ensure 85% code coverage for the pipeline?",
        "source_label": "Safe Fallback",
    },
    ("C-01", "req-cloud"): {
        "status": EvidenceStatus.NOT_FOUND,
        "excerpt": "",
        "source_location": "",
        "explanation": "No mention of cloud services (such as AWS, GCP, or Azure) or cloud deployment was found in the candidate's CV text. Note: Missing CV documentation is not proof that the candidate lacks cloud skills.",
        "suggested_question": "Have you had any exposure to cloud infrastructure or deploying applications to platforms like AWS or GCP?",
        "source_label": "Safe Fallback",
    },
    ("C-01", "req-communication"): {
        "status": EvidenceStatus.FOUND,
        "excerpt": "Authored internal documentation for DataFlow's data ingestion pipeline, including architecture diagrams and setup guides",
        "source_location": "Technical Documentation Contributions · p.2",
        "explanation": "The candidate has documented authoring internal architecture guides, diagrams, and debugging wiki pages.",
        "suggested_question": "How do you tailor technical documentation when communicating complex data flows to non-technical stakeholders?",
        "source_label": "Safe Fallback",
    },

    # -------------------------------------------------------------------------
    # C-02: Ben Okafor
    # -------------------------------------------------------------------------
    ("C-02", "req-python"): {
        "status": EvidenceStatus.FOUND,
        "excerpt": "Wrote Python scripts to automate routine infrastructure tasks such as log rotation, S3 lifecycle management, and IAM policy audits",
        "source_location": "Experience · p.1",
        "explanation": "The CV confirms practical use of Python for automating cloud infrastructure management and operational tasks.",
        "suggested_question": "What libraries or SDKs did you use in your Python scripts for automating AWS infrastructure?",
        "source_label": "Safe Fallback",
    },
    ("C-02", "req-teamwork"): {
        "status": EvidenceStatus.UNCLEAR,
        "excerpt": "Authored weekly infrastructure status reports distributed to engineering leadership summarising uptime metrics, cost analysis, and capacity forecasts",
        "source_location": "Experience · p.1",
        "explanation": "The CV mentions reporting to leadership and on-call collaboration, but does not explicitly describe working within an agile software development team.",
        "suggested_question": "Could you describe your experience participating in agile development rituals such as sprint planning or daily stand-ups?",
        "source_label": "Safe Fallback",
    },
    ("C-02", "req-testing"): {
        "status": EvidenceStatus.UNCLEAR,
        "excerpt": "Configured AWS CloudWatch alarms and dashboards for monitoring application health and resource utilisation across three production environments",
        "source_location": "Experience · p.1",
        "explanation": "The CV demonstrates monitoring, alerting, and CI/CD deployment, but does not state experience with software testing frameworks (e.g. pytest, unittest) or TDD.",
        "suggested_question": "What experience do you have writing automated unit or integration tests for your Python automation scripts?",
        "source_label": "Safe Fallback",
    },
    ("C-02", "req-cloud"): {
        "status": EvidenceStatus.FOUND,
        "excerpt": "Managed and provisioned AWS infrastructure using Terraform and CloudFormation, including EC2 instances, S3 buckets, RDS databases, and VPC configurations",
        "source_location": "Experience · p.1",
        "explanation": "Extensive documented experience provisioning and managing AWS cloud infrastructure with infrastructure-as-code tools.",
        "suggested_question": "How do you approach securing cloud infrastructure and managing least-privilege IAM permissions in AWS?",
        "source_label": "Safe Fallback",
    },
    ("C-02", "req-communication"): {
        "status": EvidenceStatus.FOUND,
        "excerpt": "Maintained comprehensive runbook documentation covering incident response procedures, deployment checklists, and rollback protocols",
        "source_location": "Experience · p.1",
        "explanation": "The CV documents maintaining operational runbooks, post-incident reviews, and weekly status reports for leadership.",
        "suggested_question": "How do you ensure operational runbooks remain accurate and up to date as infrastructure evolves?",
        "source_label": "Safe Fallback",
    },

    # -------------------------------------------------------------------------
    # C-03: Yuki Tanaka
    # -------------------------------------------------------------------------
    ("C-03", "req-python"): {
        "status": EvidenceStatus.FOUND,
        "excerpt": "Developed a prototype tool in Python that generates pytest test cases from OpenAPI specifications using Hypothesis library",
        "source_location": "Education · p.1",
        "explanation": "Strong academic and research evidence of advanced Python development for API test generation.",
        "suggested_question": "What design considerations did you encounter when generating test cases from OpenAPI specs in Python?",
        "source_label": "Safe Fallback",
    },
    ("C-03", "req-teamwork"): {
        "status": EvidenceStatus.FOUND,
        "excerpt": "Team used a Kanban board on Trello to coordinate tasks; participated in weekly sync meetings and code review sessions",
        "source_location": "Academic Projects · p.1",
        "explanation": "Documented team collaboration in a four-person group project using Kanban, weekly sync meetings, and code reviews.",
        "suggested_question": "How did your team handle code review disagreements during the bookstore API project?",
        "source_label": "Safe Fallback",
    },
    ("C-03", "req-testing"): {
        "status": EvidenceStatus.FOUND,
        "excerpt": "Personally responsible for the backend API layer and wrote comprehensive pytest test suites with 92% code coverage",
        "source_location": "Academic Projects · p.1",
        "explanation": "Direct evidence of extensive software testing with pytest and property-based testing using Hypothesis.",
        "suggested_question": "How do property-based testing and traditional unit testing complement each other in your development workflow?",
        "source_label": "Safe Fallback",
    },
    ("C-03", "req-cloud"): {
        "status": EvidenceStatus.NOT_FOUND,
        "excerpt": "",
        "source_location": "",
        "explanation": "No cloud platforms (AWS, GCP, Azure) or cloud deployments are mentioned in the CV text. Absence of text does not imply the candidate is incapable of learning cloud tooling.",
        "suggested_question": "Have you experimented with deploying any of your academic projects to cloud services or container platforms?",
        "source_label": "Safe Fallback",
    },
    ("C-03", "req-communication"): {
        "status": EvidenceStatus.FOUND,
        "excerpt": "Authored the project's technical design document and user guide, which were submitted as part of the graded deliverables",
        "source_location": "Academic Projects · p.1",
        "explanation": "The candidate has published academic papers, written a 68-page thesis, and authored technical design documentation and user guides.",
        "suggested_question": "How do you translate academic or complex algorithmic findings into concise documentation for team members?",
        "source_label": "Safe Fallback",
    },

    # -------------------------------------------------------------------------
    # C-04: Carlos Rivera
    # -------------------------------------------------------------------------
    ("C-04", "req-python"): {
        "status": EvidenceStatus.FOUND,
        "excerpt": "Completed a 16-week intensive programme covering Python fundamentals, object-oriented programming, web development with Flask, and SQL databases",
        "source_location": "Education · p.1",
        "explanation": "Evidence of Python training and practical application through building a Flask web application.",
        "suggested_question": "Can you walk through the architecture of your budget tracker application and how you implemented the backend in Flask?",
        "source_label": "Safe Fallback",
    },
    ("C-04", "req-teamwork"): {
        "status": EvidenceStatus.FOUND,
        "excerpt": "Coordinated daily stand-ups and bi-weekly retrospectives to align team priorities and track deliverables using Asana",
        "source_location": "Experience · p.1",
        "explanation": "Strong transferable evidence of facilitating cross-functional team agile ceremonies and managing project deliverables.",
        "suggested_question": "How do you plan to leverage your team coordination and agile facilitation skills in a junior software engineering role?",
        "source_label": "Safe Fallback",
    },
    ("C-04", "req-testing"): {
        "status": EvidenceStatus.NOT_FOUND,
        "excerpt": "",
        "source_location": "",
        "explanation": "No mention of software testing frameworks (e.g. pytest, unittest) or automated testing was found in the CV text. Please verify this area in the interview rather than assuming lack of skill.",
        "suggested_question": "Did your bootcamp or personal projects involve writing automated tests, or have you explored testing frameworks in Python?",
        "source_label": "Safe Fallback",
    },
    ("C-04", "req-cloud"): {
        "status": EvidenceStatus.NOT_FOUND,
        "excerpt": "",
        "source_location": "",
        "explanation": "No evidence of cloud platform experience (AWS, GCP, Azure) was found in the CV. Absence of documentation does not equal absence of ability.",
        "suggested_question": "Where is your budget tracker app hosted, and what experience have you had with cloud hosting environments?",
        "source_label": "Safe Fallback",
    },
    ("C-04", "req-communication"): {
        "status": EvidenceStatus.FOUND,
        "excerpt": "Authored campaign briefs, quarterly performance reports, and client-facing presentations totalling over 200 documents across the tenure",
        "source_location": "Experience · p.1",
        "explanation": "Extensive documented experience producing written reports, project documentation, and stakeholder presentations.",
        "suggested_question": "How will your extensive stakeholder communication experience assist you when documenting technical software requirements?",
        "source_label": "Safe Fallback",
    },

    # -------------------------------------------------------------------------
    # C-05: Fatima Al-Rashidi
    # -------------------------------------------------------------------------
    ("C-05", "req-python"): {
        "status": EvidenceStatus.FOUND,
        "excerpt": "Developed and maintained a Python-based microservices backend using FastAPI, serving a customer-facing analytics dashboard with approximately 5,000 daily active users",
        "source_location": "Experience · p.1",
        "explanation": "Documented 2 years of professional Python development with FastAPI and Django in production environments.",
        "suggested_question": "How did you structure your FastAPI microservices to handle 5,000 daily active users efficiently?",
        "source_label": "Safe Fallback",
    },
    ("C-05", "req-teamwork"): {
        "status": EvidenceStatus.FOUND,
        "excerpt": "Served as Scrum Master for a team of 6 developers for three consecutive sprints, facilitating daily stand-ups, sprint planning, and retrospective sessions",
        "source_location": "Experience · p.1",
        "explanation": "Certified ScrumMaster with documented experience facilitating agile workflows, sprint planning, and retrospectives.",
        "suggested_question": "What strategies did you find most effective as Scrum Master for unblocking team members during sprints?",
        "source_label": "Safe Fallback",
    },
    ("C-05", "req-testing"): {
        "status": EvidenceStatus.FOUND,
        "excerpt": "Wrote and maintained over 300 pytest unit tests and 45 integration tests across the microservices codebase, achieving 90% branch coverage",
        "source_location": "Experience · p.1",
        "explanation": "Extensive documented experience in automated unit, integration, and CI testing with pytest and GitHub Actions.",
        "suggested_question": "How did you manage test suite performance in your CI pipeline as the number of tests grew past 300?",
        "source_label": "Safe Fallback",
    },
    ("C-05", "req-cloud"): {
        "status": EvidenceStatus.FOUND,
        "excerpt": "Deployed two microservices to Google Cloud Platform using Cloud Run, configuring Cloud SQL (PostgreSQL) as the database backend and Cloud Storage for file uploads",
        "source_location": "Experience · p.1",
        "explanation": "Holds Google Cloud Associate Cloud Engineer certification and documents deploying production services to GCP Cloud Run.",
        "suggested_question": "How do you manage secrets and database connection pooling when deploying FastAPI apps on GCP Cloud Run?",
        "source_label": "Safe Fallback",
    },
    ("C-05", "req-communication"): {
        "status": EvidenceStatus.FOUND,
        "excerpt": "Authored sprint retrospective summaries and shared improvement action items with the broader engineering organisation",
        "source_location": "Experience · p.1",
        "explanation": "Regularly authors technical retrospectives, design documentation, and technical blog posts on Python and testing.",
        "suggested_question": "What feedback have you received on your technical blog posts, and how has writing them influenced your engineering practices?",
        "source_label": "Safe Fallback",
    },

    # -------------------------------------------------------------------------
    # C-06: Liam Chen
    # -------------------------------------------------------------------------
    ("C-06", "req-python"): {
        "status": EvidenceStatus.UNCLEAR,
        "excerpt": "Used basic Python scripts for automating build verification and log parsing tasks",
        "source_location": "Experience · p.1",
        "explanation": "The CV mentions basic Python scripting for build automation and log parsing, but primary software experience is in C and C++. Depth in Python application development is ambiguous.",
        "suggested_question": "Could you describe the scope and complexity of the Python scripts you wrote for build automation?",
        "source_label": "Safe Fallback",
    },
    ("C-06", "req-teamwork"): {
        "status": EvidenceStatus.NOT_FOUND,
        "excerpt": "",
        "source_location": "",
        "explanation": "No mention of team collaboration, agile methodologies, or working within a development team was found in the candidate's CV text. Note: Missing documentation in the CV is not proof that the candidate cannot work in a collaborative team.",
        "suggested_question": "Can you provide an example of collaborating with other engineers or stakeholders on a shared technical problem or codebase?",
        "source_label": "Safe Fallback",
    },
    ("C-06", "req-testing"): {
        "status": EvidenceStatus.FOUND,
        "excerpt": "Wrote extensive unit tests in C using the Unity and CMock testing frameworks, maintaining 80% code coverage across the firmware codebase",
        "source_location": "Experience · p.1",
        "explanation": "Demonstrates strong testing rigor and 80% coverage using C frameworks (Unity, CMock), though not in Python specifically.",
        "suggested_question": "How will your experience testing embedded C systems inform your approach to testing Python applications?",
        "source_label": "Safe Fallback",
    },
    ("C-06", "req-cloud"): {
        "status": EvidenceStatus.NOT_FOUND,
        "excerpt": "",
        "source_location": "",
        "explanation": "No evidence of cloud platforms or cloud deployment was found in the candidate's CV text. Note that absence of documentation is not proof of lack of aptitude.",
        "suggested_question": "Have you had any exposure to containerisation tools like Docker or cloud hosting environments?",
        "source_label": "Safe Fallback",
    },
    ("C-06", "req-communication"): {
        "status": EvidenceStatus.UNCLEAR,
        "excerpt": "Repository includes a minimal README with build instructions",
        "source_location": "Projects · p.2",
        "explanation": "The CV notes a minimal README and brief technical note, but does not provide evidence of comprehensive technical documentation or written reports.",
        "suggested_question": "What documentation or code comments do you typically produce to make your low-level code accessible to other developers?",
        "source_label": "Safe Fallback",
    },
}


def get_fallback_evidence(candidate_id: str, requirement_id: str) -> EvidenceResult:
    """Retrieve the verified ground-truth fallback evaluation for a candidate and requirement."""
    key = (candidate_id, requirement_id)
    if key in FALLBACK_EVALUATIONS:
        data = FALLBACK_EVALUATIONS[key].copy()
        return EvidenceResult(**data)

    # Generic safe fallback for any unspecified pair
    return EvidenceResult(
        status=EvidenceStatus.UNCLEAR,
        excerpt="",
        source_location="",
        explanation=APPROVED_FALLBACK_TEXT,
        suggested_question="Could you share your background and experience related to this requirement?",
        source_label="Safe Fallback",
    )
