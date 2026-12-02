"""Tạo dữ liệu cá nhân hóa có cấu trúc từ CV đã parse + vị trí + JD (Tuần 5 — Nhóm D).

Chức năng chính:
- Tổng hợp dữ liệu cá nhân hóa khớp trực tiếp đầu vào `QuestionSelectionRequest`
  (`cv_skills`, `cv_summary`, `focus_keywords`, `matched_topics`, `suggested_topic_distribution`,
  `skill_gaps`, `topics_to_verify`, `project_probe_hints`).
- Chỉ đọc `taxonomy.v1.json` cục bộ (KHÔNG truyền kho 255 câu hỏi, 0 token LLM).
- Tuyệt đối KHÔNG tự sinh câu hỏi mới hay ghi vào Question Bank (`DEC-001`, `DEC-005`).
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

from app.pipelines.cv_parser.normalizer import (
    SKILL_ALIAS_MAP,
    SKILL_TO_TOPICS_MAP,
    TAXONOMY_PATH,
    canonicalize_skill_name,
    load_valid_taxonomy_topics,
    normalize_cv_skills,
)
from app.schemas.common import PipelineMeta
from app.schemas.cv import (
    CvPersonalizationRequest,
    CvPersonalizationResponseData,
    NormalizedCvSkills,
    ProjectProbeHint,
    RawParsedCvData,
)

PERSONALIZER_PIPELINE_VERSION = "cv-personalizer-v1.0.0"

# Bộ chủ đề cốt lõi tham chiếu theo từng vị trí IT (đều được đối chiếu lại với taxonomy.v1.json).
POSITION_CORE_TOPICS: dict[str, list[str]] = {
    "BACKEND_DEVELOPER": ["BACKEND", "REST_API", "SQL", "DATABASE_FUNDAMENTALS", "SYSTEM_DESIGN", "AUTHENTICATION"],
    "FRONTEND_DEVELOPER": ["FRONTEND", "WEB", "JAVASCRIPT", "REST_API", "TESTING"],
    "FULLSTACK_DEVELOPER": ["BACKEND", "FRONTEND", "WEB", "REST_API", "SQL", "AUTHENTICATION"],
    "MOBILE_DEVELOPER": ["MOBILE", "REST_API", "OOP", "TESTING"],
    "SOFTWARE_ENGINEER": ["DATA_STRUCTURES_ALGORITHMS", "OOP", "DESIGN_PATTERNS", "SYSTEM_DESIGN", "TESTING", "GIT"],
    "QA_TESTER": ["TESTING", "WEB", "REST_API", "SQL", "PROBLEM_SOLVING"],
    "DATA_ANALYST": ["SQL", "DATA_ANALYSIS", "VISUALIZATION", "STATISTICS", "PYTHON"],
    "DATA_ENGINEER": ["SQL", "DATA_ENGINEERING", "DATA_MODELING", "PYTHON", "DISTRIBUTED_SYSTEMS", "CLOUD"],
    "DATA_SCIENTIST": ["MACHINE_LEARNING", "STATISTICS", "PYTHON", "MODEL_EVALUATION", "DATA_ANALYSIS"],
    "ML_ENGINEER": ["MACHINE_LEARNING", "MODEL_EVALUATION", "DEEP_LEARNING", "MLOPS", "PYTHON", "NLP"],
    "AI_ENGINEER": ["MACHINE_LEARNING", "DEEP_LEARNING", "NLP", "PYTHON", "REST_API", "MLOPS"],
    "SECURITY_ANALYST": ["SECURITY_FUNDAMENTALS", "NETWORK_SECURITY", "VULNERABILITY_ASSESSMENT", "INCIDENT_RESPONSE", "SOC"],
    "SOC_ANALYST": ["SOC", "INCIDENT_RESPONSE", "NETWORK_SECURITY", "SECURITY_FUNDAMENTALS", "MONITORING"],
    "SECURITY_ENGINEER": ["SECURITY_FUNDAMENTALS", "WEB_SECURITY", "SECURE_CODING", "CRYPTOGRAPHY", "NETWORK_SECURITY"],
    "PENETRATION_TESTER": ["PENETRATION_TESTING", "WEB_SECURITY", "VULNERABILITY_ASSESSMENT", "NETWORK_SECURITY"],
    "NETWORK_ENGINEER": ["COMPUTER_NETWORKS", "ROUTING_SWITCHING", "NETWORK_SECURITY", "LINUX"],
    "SYSTEM_ADMINISTRATOR": ["LINUX", "WINDOWS_SERVER", "SERVER_ADMINISTRATION", "COMPUTER_NETWORKS", "MONITORING"],
    "SYSTEM_ENGINEER": ["LINUX", "OPERATING_SYSTEMS", "SERVER_ADMINISTRATION", "CLOUD", "MONITORING"],
    "DEVOPS_ENGINEER": ["CICD", "DOCKER", "CLOUD", "KUBERNETES", "LINUX", "INFRASTRUCTURE_AS_CODE"],
    "CLOUD_ENGINEER": ["CLOUD", "INFRASTRUCTURE_AS_CODE", "KUBERNETES", "DOCKER", "NETWORK_SECURITY"],
    "SRE": ["MONITORING", "CLOUD", "KUBERNETES", "LINUX", "DISTRIBUTED_SYSTEMS", "INCIDENT_RESPONSE"],
    "DATABASE_ADMINISTRATOR": ["SQL", "DATABASE_FUNDAMENTALS", "DATA_MODELING", "SERVER_ADMINISTRATION", "MONITORING"],
    "DATABASE_ENGINEER": ["SQL", "DATABASE_FUNDAMENTALS", "DATA_MODELING", "DATA_ENGINEERING"],
    "IT_SUPPORT": ["HARDWARE_TROUBLESHOOTING", "OS_TROUBLESHOOTING", "NETWORK_TROUBLESHOOTING", "USER_SUPPORT"],
    "HELPDESK": ["HELPDESK_OPERATIONS", "USER_SUPPORT", "OS_TROUBLESHOOTING", "IT_ASSET_MANAGEMENT"],
    "TECHNICAL_SUPPORT": ["OS_TROUBLESHOOTING", "NETWORK_TROUBLESHOOTING", "USER_SUPPORT", "HARDWARE_TROUBLESHOOTING"],
    "GENERAL_IT": ["PROGRAMMING_FUNDAMENTALS", "DATABASE_FUNDAMENTALS", "COMPUTER_NETWORKS", "OPERATING_SYSTEMS"],
}


@lru_cache(maxsize=1)
def _load_taxonomy_version(taxonomy_path: Path = TAXONOMY_PATH) -> str:
    """Đọc phiên bản `taxonomy_version` từ `taxonomy.v1.json` để gắn vào `PipelineMeta`."""
    data = json.loads(taxonomy_path.read_text(encoding="utf-8"))
    return str(data.get("taxonomy_version", "1.0.0"))


def extract_jd_skills_and_topics(
    jd_text: str | None,
    *,
    taxonomy_path: Path = TAXONOMY_PATH,
) -> tuple[list[str], list[str]]:
    """Trích xuất kỹ năng và mã `topic_id` hợp lệ từ văn bản JD (nếu có) bằng đối chiếu từ khóa cục bộ."""
    if not jd_text or not jd_text.strip():
        return [], []

    valid_topic_ids, topic_name_to_id = load_valid_taxonomy_topics(taxonomy_path)
    lower_jd = jd_text.lower()

    found_skills: list[str] = []
    seen_skills: set[str] = set()
    # Sắp xếp alias dài trước để tránh khớp nhầm chuỗi ngắn.
    for alias in sorted(SKILL_ALIAS_MAP.keys(), key=len, reverse=True):
        pattern = r"(?<![A-Za-z0-9_])" + re.escape(alias) + r"(?![A-Za-z0-9_])"
        if re.search(pattern, lower_jd):
            canonical = SKILL_ALIAS_MAP[alias]
            key = canonical.lower()
            if key not in seen_skills:
                seen_skills.add(key)
                found_skills.append(canonical)

    found_topics: list[str] = []
    seen_topics: set[str] = set()
    for skill in found_skills:
        for tid in SKILL_TO_TOPICS_MAP.get(skill, []):
            if tid in valid_topic_ids and tid not in seen_topics:
                seen_topics.add(tid)
                found_topics.append(tid)

    # Đối chiếu thêm tên/mã topic xuất hiện trực tiếp trong JD.
    for name_key, tid in topic_name_to_id.items():
        if len(name_key) < 3 or tid in seen_topics:
            continue
        pattern = r"(?<![A-Za-z0-9_])" + re.escape(name_key) + r"(?![A-Za-z0-9_])"
        if re.search(pattern, lower_jd) and tid in valid_topic_ids:
            seen_topics.add(tid)
            found_topics.append(tid)

    return found_skills, found_topics


def _build_cv_summary(
    parsed_cv: RawParsedCvData,
    normalized: NormalizedCvSkills,
    position_id: str,
) -> str:
    """Tạo chuỗi tóm tắt ngắn gọn từ thông tin có thật trong CV để đưa vào `QuestionSelectionRequest.cv_summary`."""
    if parsed_cv.summary and len(parsed_cv.summary.strip()) >= 20:
        return parsed_cv.summary.strip()[:500]

    parts: list[str] = [f"Ứng viên mục tiêu vị trí {position_id.replace('_', ' ')}."]
    if parsed_cv.total_experience_months is not None:
        parts.append(f"Kinh nghiệm ghi nhận: {parsed_cv.total_experience_months} tháng.")
    if parsed_cv.education:
        edu = parsed_cv.education[0]
        edu_bits = [x for x in [edu.degree, edu.major, edu.school] if x]
        if edu_bits:
            parts.append("Học vấn: " + " - ".join(edu_bits) + ".")
    if normalized.canonical_skills:
        parts.append("Kỹ năng chính: " + ", ".join(normalized.canonical_skills[:8]) + ".")
    if parsed_cv.projects:
        proj_names = [p.name for p in parsed_cv.projects[:3]]
        parts.append(f"Dự án tiêu biểu ({len(parsed_cv.projects)}): {', '.join(proj_names)}.")

    return " ".join(parts)


def _compute_suggested_topic_distribution(
    matched_topics: list[str],
    topics_to_verify: list[str],
    position_core_topics: list[str],
    jd_topics: list[str],
    *,
    max_topics: int = 4,
) -> dict[str, float]:
    """Tính tỷ lệ phân bổ chủ đề đề xuất (tổng chính xác = `1.0`) khớp `QuestionSelectionRequest.topic_distribution`."""
    core_set = set(position_core_topics)
    jd_set = set(jd_topics)
    verify_set = set(topics_to_verify)

    # Xếp hạng ưu tiên chủ đề: khớp JD + cốt lõi vị trí > khớp cốt lõi > khớp CV > cần kiểm chứng.
    candidate_topics: list[str] = []
    for tid in matched_topics + topics_to_verify + position_core_topics:
        if tid not in candidate_topics:
            candidate_topics.append(tid)

    if not candidate_topics:
        return {}

    scored: list[tuple[float, str]] = []
    for tid in candidate_topics:
        weight = 1.0
        if tid in core_set:
            weight += 0.8
        if tid in jd_set:
            weight += 0.7
        if tid in verify_set:
            weight += 0.3
        scored.append((weight, tid))

    scored.sort(key=lambda item: (-item[0], item[1]))
    top_items = scored[:max_topics]
    total_w = sum(w for w, _ in top_items)
    if total_w <= 0:
        return {}

    # Làm tròn 2 chữ số thập phân và điều chỉnh phần tử đầu tiên để tổng đúng bằng 1.0.
    raw_dist = {tid: round(w / total_w, 2) for w, tid in top_items}
    diff = round(1.0 - sum(raw_dist.values()), 2)
    first_tid = top_items[0][1]
    raw_dist[first_tid] = round(max(0.05, raw_dist[first_tid] + diff), 2)
    return raw_dist


def _build_project_probe_hints(parsed_cv: RawParsedCvData) -> list[ProjectProbeHint]:
    """Tạo gợi ý các khía cạnh kỹ thuật nên đào sâu cho từng dự án thật trong CV (không sinh câu hỏi mới)."""
    hints: list[ProjectProbeHint] = []
    for proj in parsed_cv.projects[:5]:
        canon_techs: list[str] = []
        seen: set[str] = set()
        for raw_t in proj.technologies:
            ct = canonicalize_skill_name(raw_t)
            if ct and ct.lower() not in seen:
                seen.add(ct.lower())
                canon_techs.append(ct)

        aspects: list[str] = []
        if canon_techs:
            aspects.append(f"Kiến trúc, cách áp dụng và đánh đổi kỹ thuật khi dùng {', '.join(canon_techs[:4])}")
        if proj.role:
            aspects.append(f"Phạm vi đóng góp trực tiếp với vai trò {proj.role}")
        if proj.responsibilities:
            aspects.append(f"Chi tiết triển khai hạng mục: {proj.responsibilities[0]}")
        if proj.achievements:
            aspects.append(f"Cách đo lường và kiểm chứng kết quả: {proj.achievements[0]}")
        if not aspects:
            aspects.append("Bài toán nghiệp vụ, thách thức kỹ thuật lớn nhất và cách xử lý trong dự án")

        hints.append(
            ProjectProbeHint(
                project_name=proj.name,
                role=proj.role,
                technologies=canon_techs,
                probe_aspects=aspects[:3],
            )
        )
    return hints


def build_personalization_data(
    request: CvPersonalizationRequest,
    *,
    taxonomy_path: Path = TAXONOMY_PATH,
) -> CvPersonalizationResponseData:
    """Tổng hợp dữ liệu cá nhân hóa có cấu trúc từ `parsed_cv`, `position_id`, `target_level`, `jd_text`."""
    valid_topic_ids, _ = load_valid_taxonomy_topics(taxonomy_path)
    normalized: NormalizedCvSkills = (
        request.normalized_skills
        if request.normalized_skills is not None
        else normalize_cv_skills(request.parsed_cv, taxonomy_path=taxonomy_path)
    )

    position_core_topics = [
        tid for tid in POSITION_CORE_TOPICS.get(request.position_id, []) if tid in valid_topic_ids
    ]
    jd_skills, jd_topics = extract_jd_skills_and_topics(request.jd_text, taxonomy_path=taxonomy_path)

    cv_topic_set = set(normalized.mapped_topic_ids)
    priority_target_topics = list(dict.fromkeys(jd_topics + position_core_topics))

    # 1. `matched_topics`: ưu tiên chủ đề CV trùng với vị trí/JD trước, sau đó các chủ đề CV còn lại.
    matched_topics: list[str] = [tid for tid in priority_target_topics if tid in cv_topic_set]
    for tid in normalized.mapped_topic_ids:
        if tid not in matched_topics:
            matched_topics.append(tid)

    # 2. `skill_gaps`: chủ đề cốt lõi vị trí / JD chưa có trong CV + kỹ năng JD chưa có trong CV.
    canonical_lower = {s.lower() for s in normalized.canonical_skills}
    skill_gaps: list[str] = [tid for tid in priority_target_topics if tid not in cv_topic_set]
    for jskill in jd_skills:
        if jskill.lower() not in canonical_lower and jskill not in skill_gaps:
            skill_gaps.append(jskill)

    # 3. `topics_to_verify`: chủ đề từ kỹ năng chỉ ghi `explicit` (chưa thấy trong dự án) + tối đa 2 core topic thiếu.
    project_lower = {s.lower() for s in normalized.project_skills}
    explicit_only_skills = [s for s in normalized.explicit_skills if s.lower() not in project_lower]
    topics_to_verify: list[str] = []
    for skill in explicit_only_skills:
        for tid in SKILL_TO_TOPICS_MAP.get(skill, []):
            if tid in valid_topic_ids and tid not in topics_to_verify:
                topics_to_verify.append(tid)
    for tid in position_core_topics:
        if tid not in cv_topic_set and tid not in topics_to_verify:
            topics_to_verify.append(tid)
            if len(topics_to_verify) >= 5:
                break

    # 4. `focus_keywords`: ưu tiên giao nhau giữa CV & JD -> project_skills -> explicit_skills.
    jd_lower = {s.lower() for s in jd_skills}
    focus_keywords: list[str] = []
    for group in (
        [s for s in normalized.canonical_skills if s.lower() in jd_lower],
        normalized.project_skills,
        normalized.explicit_skills,
        jd_skills,
    ):
        for kw in group:
            if kw not in focus_keywords:
                focus_keywords.append(kw)
                if len(focus_keywords) >= 12:
                    break
        if len(focus_keywords) >= 12:
            break

    # 5. `suggested_topic_distribution` (tổng = 1.0) & `cv_summary` & `project_probe_hints`.
    suggested_dist = _compute_suggested_topic_distribution(
        matched_topics=matched_topics,
        topics_to_verify=topics_to_verify,
        position_core_topics=position_core_topics,
        jd_topics=jd_topics,
    )
    cv_summary = _build_cv_summary(request.parsed_cv, normalized, request.position_id)
    project_probe_hints = _build_project_probe_hints(request.parsed_cv)

    return CvPersonalizationResponseData(
        position_id=request.position_id,
        target_level=request.target_level,
        cv_skills=list(normalized.canonical_skills),
        cv_summary=cv_summary,
        focus_keywords=focus_keywords,
        matched_topics=matched_topics,
        suggested_topic_distribution=suggested_dist,
        skill_gaps=skill_gaps,
        topics_to_verify=topics_to_verify,
        project_probe_hints=project_probe_hints,
        meta=PipelineMeta(
            model_version=f"taxonomy-v{_load_taxonomy_version(taxonomy_path)}",
            pipeline_version=PERSONALIZER_PIPELINE_VERSION,
        ),
    )
