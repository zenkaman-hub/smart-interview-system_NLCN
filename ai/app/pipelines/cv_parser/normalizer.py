"""Chuẩn hóa kỹ năng, gom nhóm lĩnh vực và ánh xạ `topic_ids` từ `taxonomy.v1.json` (Tuần 5 — Nhóm C).

Chức năng chính:
- Chuẩn hóa tên kỹ năng/công nghệ biến thể về tên chuẩn (VD: `ReactJS` -> `React`,
  `SpringBoot` -> `Spring Boot`, `Postgres` -> `PostgreSQL`, `K8s` -> `Kubernetes`).
- Gom nhóm kỹ năng theo lĩnh vực IT (`Backend`, `Frontend`, `Database`, `DevOps & Cloud`,
  `AI & Data`, `Security`, `Mobile`, `Foundations & Tools`, `Other`).
- Phân biệt rõ kỹ năng nêu trực tiếp (`explicit_skills`) và kỹ năng sử dụng trong ngữ cảnh
  dự án/kinh nghiệm (`project_skills`).
- Đọc chỉ đọc `ai/datasets/question_bank/schemas/taxonomy.v1.json` để ánh xạ sang các mã
  `topic_ids` hợp lệ, đảm bảo tuyệt đối không trả mã chủ đề ngoài taxonomy khóa.
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

from app.schemas.cv import NormalizedCvSkills, RawParsedCvData

TAXONOMY_PATH = (
    Path(__file__).resolve().parents[3]
    / "datasets"
    / "question_bank"
    / "schemas"
    / "taxonomy.v1.json"
)

# Ánh xạ alias (chữ thường đã gọn khoảng trắng) -> tên kỹ năng chuẩn (canonical).
SKILL_ALIAS_MAP: dict[str, str] = {
    # Languages & Foundations
    "java": "Java",
    "core java": "Java",
    "java 8": "Java",
    "java 17": "Java",
    "java 21": "Java",
    "python": "Python",
    "python3": "Python",
    "py": "Python",
    "js": "JavaScript",
    "javascript": "JavaScript",
    "es6": "JavaScript",
    "ts": "TypeScript",
    "typescript": "TypeScript",
    "c#": "C#",
    "csharp": "C#",
    "golang": "Go",
    "go": "Go",
    "c++": "C++",
    "cpp": "C++",
    "oop": "OOP",
    "object-oriented programming": "OOP",
    "dsa": "Data Structures & Algorithms",
    "data structures": "Data Structures & Algorithms",
    "algorithms": "Data Structures & Algorithms",
    "data structures and algorithms": "Data Structures & Algorithms",
    "git": "Git",
    "github": "Git",
    "gitlab": "Git",
    "design patterns": "Design Patterns",
    # Backend
    "spring": "Spring Boot",
    "springboot": "Spring Boot",
    "spring boot": "Spring Boot",
    "spring mvc": "Spring Boot",
    "spring security": "Spring Security",
    "hibernate": "Hibernate",
    "jpa": "JPA",
    "fastapi": "FastAPI",
    "django": "Django",
    "flask": "Flask",
    "node": "Node.js",
    "nodejs": "Node.js",
    "node.js": "Node.js",
    "express": "Express.js",
    "expressjs": "Express.js",
    "express.js": "Express.js",
    "nestjs": "NestJS",
    "nest.js": "NestJS",
    "rest": "REST API",
    "rest api": "REST API",
    "restful": "REST API",
    "restful api": "REST API",
    "graphql": "GraphQL",
    "grpc": "gRPC",
    "microservices": "Microservices",
    "microservice": "Microservices",
    "system design": "System Design",
    "distributed systems": "Distributed Systems",
    "kafka": "Apache Kafka",
    "apache kafka": "Apache Kafka",
    "rabbitmq": "RabbitMQ",
    # Frontend & Web
    "react": "React",
    "reactjs": "React",
    "react.js": "React",
    "next": "Next.js",
    "nextjs": "Next.js",
    "next.js": "Next.js",
    "vue": "Vue.js",
    "vuejs": "Vue.js",
    "vue.js": "Vue.js",
    "angular": "Angular",
    "html": "HTML",
    "html5": "HTML",
    "css": "CSS",
    "css3": "CSS",
    "tailwind": "Tailwind CSS",
    "tailwindcss": "Tailwind CSS",
    "tailwind css": "Tailwind CSS",
    "redux": "Redux",
    # Mobile
    "flutter": "Flutter",
    "react native": "React Native",
    "android": "Android",
    "ios": "iOS",
    "kotlin": "Kotlin",
    "swift": "Swift",
    # Database
    "sql": "SQL",
    "mysql": "MySQL",
    "postgres": "PostgreSQL",
    "postgresql": "PostgreSQL",
    "mssql": "SQL Server",
    "sql server": "SQL Server",
    "oracle": "Oracle DB",
    "mongodb": "MongoDB",
    "mongo": "MongoDB",
    "redis": "Redis",
    "elasticsearch": "Elasticsearch",
    # DevOps & Cloud & System
    "docker": "Docker",
    "docker compose": "Docker",
    "k8s": "Kubernetes",
    "kubernetes": "Kubernetes",
    "ci/cd": "CI/CD",
    "cicd": "CI/CD",
    "github actions": "GitHub Actions",
    "gitlab ci": "GitLab CI",
    "jenkins": "Jenkins",
    "aws": "AWS",
    "amazon web services": "AWS",
    "gcp": "GCP",
    "google cloud": "GCP",
    "azure": "Azure",
    "linux": "Linux",
    "ubuntu": "Linux",
    "nginx": "Nginx",
    "terraform": "Terraform",
    "ansible": "Ansible",
    "prometheus": "Prometheus",
    "grafana": "Grafana",
    # AI & Data
    "machine learning": "Machine Learning",
    "ml": "Machine Learning",
    "deep learning": "Deep Learning",
    "dl": "Deep Learning",
    "nlp": "NLP",
    "natural language processing": "NLP",
    "pytorch": "PyTorch",
    "tensorflow": "TensorFlow",
    "scikit-learn": "Scikit-learn",
    "sklearn": "Scikit-learn",
    "pandas": "Pandas",
    "numpy": "NumPy",
    "mlops": "MLOps",
    "spark": "Apache Spark",
    "airflow": "Apache Airflow",
    "power bi": "Power BI",
    "tableau": "Tableau",
    # Security & Testing
    "jwt": "JWT",
    "oauth": "OAuth2",
    "oauth2": "OAuth2",
    "owasp": "OWASP",
    "penetration testing": "Penetration Testing",
    "pentest": "Penetration Testing",
    "junit": "JUnit",
    "pytest": "Pytest",
    "selenium": "Selenium",
    "postman": "Postman",
}

# Ánh xạ kỹ năng chuẩn -> lĩnh vực IT.
SKILL_DOMAIN_MAP: dict[str, str] = {
    "Java": "Backend",
    "Python": "Backend",
    "C#": "Backend",
    "Go": "Backend",
    "Spring Boot": "Backend",
    "Spring Security": "Backend",
    "Hibernate": "Backend",
    "JPA": "Backend",
    "FastAPI": "Backend",
    "Django": "Backend",
    "Flask": "Backend",
    "Node.js": "Backend",
    "Express.js": "Backend",
    "NestJS": "Backend",
    "REST API": "Backend",
    "GraphQL": "Backend",
    "gRPC": "Backend",
    "Microservices": "Backend",
    "System Design": "Backend",
    "Distributed Systems": "Backend",
    "Apache Kafka": "Backend",
    "RabbitMQ": "Backend",
    "JavaScript": "Frontend",
    "TypeScript": "Frontend",
    "React": "Frontend",
    "Next.js": "Frontend",
    "Vue.js": "Frontend",
    "Angular": "Frontend",
    "HTML": "Frontend",
    "CSS": "Frontend",
    "Tailwind CSS": "Frontend",
    "Redux": "Frontend",
    "Flutter": "Mobile",
    "React Native": "Mobile",
    "Android": "Mobile",
    "iOS": "Mobile",
    "Kotlin": "Mobile",
    "Swift": "Mobile",
    "SQL": "Database",
    "MySQL": "Database",
    "PostgreSQL": "Database",
    "SQL Server": "Database",
    "Oracle DB": "Database",
    "MongoDB": "Database",
    "Redis": "Database",
    "Elasticsearch": "Database",
    "Docker": "DevOps & Cloud",
    "Kubernetes": "DevOps & Cloud",
    "CI/CD": "DevOps & Cloud",
    "GitHub Actions": "DevOps & Cloud",
    "GitLab CI": "DevOps & Cloud",
    "Jenkins": "DevOps & Cloud",
    "AWS": "DevOps & Cloud",
    "GCP": "DevOps & Cloud",
    "Azure": "DevOps & Cloud",
    "Linux": "DevOps & Cloud",
    "Nginx": "DevOps & Cloud",
    "Terraform": "DevOps & Cloud",
    "Ansible": "DevOps & Cloud",
    "Prometheus": "DevOps & Cloud",
    "Grafana": "DevOps & Cloud",
    "Machine Learning": "AI & Data",
    "Deep Learning": "AI & Data",
    "NLP": "AI & Data",
    "PyTorch": "AI & Data",
    "TensorFlow": "AI & Data",
    "Scikit-learn": "AI & Data",
    "Pandas": "AI & Data",
    "NumPy": "AI & Data",
    "MLOps": "AI & Data",
    "Apache Spark": "AI & Data",
    "Apache Airflow": "AI & Data",
    "Power BI": "AI & Data",
    "Tableau": "AI & Data",
    "JWT": "Security",
    "OAuth2": "Security",
    "OWASP": "Security",
    "Penetration Testing": "Security",
    "C++": "Foundations & Tools",
    "OOP": "Foundations & Tools",
    "Data Structures & Algorithms": "Foundations & Tools",
    "Git": "Foundations & Tools",
    "Design Patterns": "Foundations & Tools",
    "JUnit": "Foundations & Tools",
    "Pytest": "Foundations & Tools",
    "Selenium": "Foundations & Tools",
    "Postman": "Foundations & Tools",
}

# Ánh xạ kỹ năng chuẩn -> danh sách mã `topic_id` trong `taxonomy.v1.json`.
SKILL_TO_TOPICS_MAP: dict[str, list[str]] = {
    "Java": ["JAVA", "BACKEND"],
    "Spring Boot": ["JAVA", "BACKEND", "REST_API"],
    "Spring Security": ["JAVA", "AUTHENTICATION", "WEB_SECURITY"],
    "Hibernate": ["JAVA", "DATABASE_FUNDAMENTALS"],
    "JPA": ["JAVA", "DATABASE_FUNDAMENTALS"],
    "Python": ["PYTHON"],
    "FastAPI": ["PYTHON", "BACKEND", "REST_API"],
    "Django": ["PYTHON", "BACKEND", "WEB"],
    "Flask": ["PYTHON", "BACKEND", "REST_API"],
    "Node.js": ["JAVASCRIPT", "BACKEND"],
    "Express.js": ["JAVASCRIPT", "BACKEND", "REST_API"],
    "NestJS": ["JAVASCRIPT", "BACKEND", "REST_API"],
    "JavaScript": ["JAVASCRIPT", "FRONTEND", "WEB"],
    "TypeScript": ["JAVASCRIPT", "FRONTEND"],
    "React": ["FRONTEND", "WEB", "JAVASCRIPT"],
    "Next.js": ["FRONTEND", "WEB", "JAVASCRIPT"],
    "Vue.js": ["FRONTEND", "WEB", "JAVASCRIPT"],
    "Angular": ["FRONTEND", "WEB", "JAVASCRIPT"],
    "HTML": ["WEB", "FRONTEND"],
    "CSS": ["WEB", "FRONTEND"],
    "Tailwind CSS": ["FRONTEND", "WEB"],
    "Redux": ["FRONTEND", "JAVASCRIPT"],
    "REST API": ["REST_API", "BACKEND", "WEB"],
    "GraphQL": ["BACKEND", "WEB"],
    "gRPC": ["BACKEND", "DISTRIBUTED_SYSTEMS"],
    "Microservices": ["SYSTEM_DESIGN", "DISTRIBUTED_SYSTEMS", "BACKEND"],
    "System Design": ["SYSTEM_DESIGN"],
    "Distributed Systems": ["DISTRIBUTED_SYSTEMS", "SYSTEM_DESIGN"],
    "Apache Kafka": ["DISTRIBUTED_SYSTEMS", "DATA_ENGINEERING"],
    "RabbitMQ": ["DISTRIBUTED_SYSTEMS", "BACKEND"],
    "SQL": ["SQL", "DATABASE_FUNDAMENTALS"],
    "MySQL": ["SQL", "DATABASE_FUNDAMENTALS"],
    "PostgreSQL": ["SQL", "DATABASE_FUNDAMENTALS"],
    "SQL Server": ["SQL", "DATABASE_FUNDAMENTALS"],
    "Oracle DB": ["SQL", "DATABASE_FUNDAMENTALS"],
    "MongoDB": ["DATABASE_FUNDAMENTALS"],
    "Redis": ["DATABASE_FUNDAMENTALS", "SYSTEM_DESIGN"],
    "Elasticsearch": ["DATABASE_FUNDAMENTALS", "SYSTEM_DESIGN"],
    "Docker": ["DOCKER"],
    "Kubernetes": ["KUBERNETES", "CLOUD"],
    "CI/CD": ["CICD"],
    "GitHub Actions": ["CICD", "GIT"],
    "GitLab CI": ["CICD", "GIT"],
    "Jenkins": ["CICD"],
    "AWS": ["CLOUD"],
    "GCP": ["CLOUD"],
    "Azure": ["CLOUD"],
    "Linux": ["LINUX", "OPERATING_SYSTEMS"],
    "Nginx": ["SERVER_ADMINISTRATION", "WEB"],
    "Terraform": ["INFRASTRUCTURE_AS_CODE", "CLOUD"],
    "Ansible": ["INFRASTRUCTURE_AS_CODE", "LINUX"],
    "Prometheus": ["MONITORING"],
    "Grafana": ["MONITORING"],
    "Machine Learning": ["MACHINE_LEARNING", "MODEL_EVALUATION"],
    "Deep Learning": ["DEEP_LEARNING", "MACHINE_LEARNING"],
    "NLP": ["NLP", "MACHINE_LEARNING"],
    "PyTorch": ["DEEP_LEARNING", "PYTHON"],
    "TensorFlow": ["DEEP_LEARNING", "PYTHON"],
    "Scikit-learn": ["MACHINE_LEARNING", "PYTHON"],
    "Pandas": ["DATA_ANALYSIS", "PYTHON"],
    "NumPy": ["DATA_ANALYSIS", "PYTHON"],
    "MLOps": ["MLOPS"],
    "Apache Spark": ["DATA_ENGINEERING"],
    "Apache Airflow": ["DATA_ENGINEERING"],
    "Power BI": ["VISUALIZATION", "DATA_ANALYSIS"],
    "Tableau": ["VISUALIZATION", "DATA_ANALYSIS"],
    "JWT": ["AUTHENTICATION", "WEB_SECURITY"],
    "OAuth2": ["AUTHENTICATION", "WEB_SECURITY"],
    "OWASP": ["WEB_SECURITY", "SECURE_CODING"],
    "Penetration Testing": ["PENETRATION_TESTING", "SECURITY_FUNDAMENTALS"],
    "Flutter": ["MOBILE"],
    "React Native": ["MOBILE", "JAVASCRIPT"],
    "Android": ["MOBILE"],
    "iOS": ["MOBILE"],
    "Kotlin": ["MOBILE"],
    "Swift": ["MOBILE"],
    "OOP": ["OOP"],
    "Data Structures & Algorithms": ["DATA_STRUCTURES_ALGORITHMS", "PROBLEM_SOLVING"],
    "Git": ["GIT"],
    "Design Patterns": ["DESIGN_PATTERNS"],
    "JUnit": ["TESTING", "JAVA"],
    "Pytest": ["TESTING", "PYTHON"],
    "Selenium": ["TESTING"],
    "Postman": ["TESTING", "REST_API"],
}

_SPACE_RE = re.compile(r"\s+")


@lru_cache(maxsize=1)
def load_valid_taxonomy_topics(taxonomy_path: Path = TAXONOMY_PATH) -> tuple[frozenset[str], dict[str, str]]:
    """Đọc chỉ đọc `taxonomy.v1.json` để lấy tập `topic_id` hợp lệ và bảng tên chuẩn -> mã topic."""
    data = json.loads(taxonomy_path.read_text(encoding="utf-8"))
    valid_ids: set[str] = set()
    name_to_id: dict[str, str] = {}
    for topic in data.get("topics", []):
        tid = str(topic["id"]).strip().upper()
        name = str(topic.get("name", "")).strip().lower()
        if tid:
            valid_ids.add(tid)
            name_to_id[tid.lower()] = tid
            if name:
                name_to_id[name] = tid
    return frozenset(valid_ids), name_to_id


def canonicalize_skill_name(raw_skill: str) -> str:
    """Chuẩn hóa một tên kỹ năng/công nghệ về dạng chuẩn thống nhất (canonical)."""
    cleaned = _SPACE_RE.sub(" ", raw_skill.strip())
    if not cleaned:
        return ""
    lookup_key = cleaned.lower()
    if lookup_key in SKILL_ALIAS_MAP:
        return SKILL_ALIAS_MAP[lookup_key]
    # Thử bỏ khoảng trắng thừa cho các tên viết dính kiểu `SpringBoot` / `ReactJS`.
    compact_key = lookup_key.replace(" ", "")
    if compact_key in SKILL_ALIAS_MAP:
        return SKILL_ALIAS_MAP[compact_key]
    return cleaned


def _dedupe_canonical_list(raw_items: list[str]) -> list[str]:
    """Chuẩn hóa và khử trùng lặp danh sách kỹ năng, giữ nguyên thứ tự xuất hiện đầu tiên."""
    result: list[str] = []
    seen: set[str] = set()
    for raw in raw_items:
        canonical = canonicalize_skill_name(raw)
        if not canonical:
            continue
        key = canonical.lower()
        if key not in seen:
            seen.add(key)
            result.append(canonical)
    return result


def normalize_cv_skills(
    parsed_cv: RawParsedCvData,
    *,
    taxonomy_path: Path = TAXONOMY_PATH,
) -> NormalizedCvSkills:
    """Chuẩn hóa kỹ năng từ CV, tách `explicit_skills` vs `project_skills` và ánh xạ sang `taxonomy.v1.json`."""
    valid_topic_ids, topic_name_to_id = load_valid_taxonomy_topics(taxonomy_path)

    # 1. Phân biệt rõ kỹ năng nêu trực tiếp và kỹ năng trong ngữ cảnh dự án / kinh nghiệm.
    explicit_raw = list(parsed_cv.skills) + list(parsed_cv.programming_languages_and_tech)
    project_raw: list[str] = []
    for proj in parsed_cv.projects:
        project_raw.extend(proj.technologies)
    for exp in parsed_cv.work_experience:
        project_raw.extend(exp.technologies)

    explicit_skills = _dedupe_canonical_list(explicit_raw)
    project_skills = _dedupe_canonical_list(project_raw)
    canonical_skills = _dedupe_canonical_list(explicit_skills + project_skills)

    # 2. Gom nhóm kỹ năng theo lĩnh vực IT.
    skills_by_domain: dict[str, list[str]] = {}
    for skill in canonical_skills:
        domain = SKILL_DOMAIN_MAP.get(skill, "Other")
        skills_by_domain.setdefault(domain, []).append(skill)

    # 3. Ánh xạ kỹ năng sang `topic_ids` hợp lệ từ `taxonomy.v1.json`.
    mapped_topics: list[str] = []
    seen_topics: set[str] = set()
    unmapped_skills: list[str] = []

    for skill in canonical_skills:
        candidates = list(SKILL_TO_TOPICS_MAP.get(skill, []))
        # Thử khớp trực tiếp tên kỹ năng với tên/mã topic trong taxonomy.v1.json nếu chưa có trong map.
        direct_tid = topic_name_to_id.get(skill.lower())
        if direct_tid:
            candidates.append(direct_tid)

        valid_for_skill = [tid for tid in candidates if tid in valid_topic_ids]
        if not valid_for_skill:
            unmapped_skills.append(skill)
            continue

        for tid in valid_for_skill:
            if tid not in seen_topics:
                seen_topics.add(tid)
                mapped_topics.append(tid)

    return NormalizedCvSkills(
        canonical_skills=canonical_skills,
        explicit_skills=explicit_skills,
        project_skills=project_skills,
        skills_by_domain=skills_by_domain,
        mapped_topic_ids=mapped_topics,
        unmapped_skills=unmapped_skills,
    )
