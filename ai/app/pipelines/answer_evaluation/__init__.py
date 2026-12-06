"""Gói pipeline chấm điểm câu trả lời phỏng vấn theo kiến trúc Hybrid `DEC-007` (Tuần 7).

Chức năng chính:
- Xuất các thành phần cốt lõi: Pre-check Gate, Semantic Check (`multilingual-e5-base`),
  Rubrics (`technical-v1`, `behavioral-v1`, `follow_up-v1`), LLM Evaluator và Deterministic Score Aggregator.
"""

from app.pipelines.answer_evaluation.aggregator import (
    DISCRETE_TO_100_MAP,
    PIPELINE_VERSION,
    aggregate_evaluation_result,
    build_delivery_metrics_block,
    build_gate_shortcircuit_response,
    convert_discrete_to_100,
    reconcile_concept_checks,
)
from app.pipelines.answer_evaluation.evaluator import (
    LlmEvaluationOutcome,
    evaluate_with_llm,
)
from app.pipelines.answer_evaluation.precheck import (
    MIN_MEANINGFUL_WORDS,
    PrecheckResult,
    count_words,
    normalize_transcript,
    run_precheck_gate,
    wrap_candidate_answer,
)
from app.pipelines.answer_evaluation.rubrics import (
    BEHAVIORAL_RUBRIC,
    FOLLOW_UP_RUBRIC,
    PROMPT_VERSION,
    TECHNICAL_RUBRIC,
    RubricCriterionSpec,
    RubricTemplate,
    build_evaluation_prompts,
    select_rubric_template,
)
from app.pipelines.answer_evaluation.semantic_check import (
    SemanticCheckResult,
    classify_semantic_signal,
    compute_cosine_similarity,
    run_semantic_check,
)

__all__ = [
    "BEHAVIORAL_RUBRIC",
    "DISCRETE_TO_100_MAP",
    "FOLLOW_UP_RUBRIC",
    "MIN_MEANINGFUL_WORDS",
    "PIPELINE_VERSION",
    "PROMPT_VERSION",
    "TECHNICAL_RUBRIC",
    "LlmEvaluationOutcome",
    "PrecheckResult",
    "RubricCriterionSpec",
    "RubricTemplate",
    "SemanticCheckResult",
    "aggregate_evaluation_result",
    "build_delivery_metrics_block",
    "build_evaluation_prompts",
    "build_gate_shortcircuit_response",
    "classify_semantic_signal",
    "compute_cosine_similarity",
    "convert_discrete_to_100",
    "count_words",
    "evaluate_with_llm",
    "normalize_transcript",
    "reconcile_concept_checks",
    "run_precheck_gate",
    "run_semantic_check",
    "select_rubric_template",
    "wrap_candidate_answer",
]
