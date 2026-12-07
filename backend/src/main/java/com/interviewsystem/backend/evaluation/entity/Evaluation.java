package com.interviewsystem.backend.evaluation.entity;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.PrePersist;
import jakarta.persistence.Table;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

import java.math.BigDecimal;
import java.time.LocalDateTime;

@Getter
@Setter
@NoArgsConstructor
@Entity
@Table(name = "evaluations")
public class Evaluation {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "evaluation_id")
    private Long id;

    @Column(name = "answer_id", nullable = false, unique = true)
    private Long answerId;

    @Column(name = "gate_decision", nullable = false, length = 30)
    private String gateDecision = "ANSWER";

    @Column(name = "gate_reason", columnDefinition = "TEXT")
    private String gateReason;

    @Column(name = "content_score", precision = 5, scale = 2)
    private BigDecimal contentScore;

    @Column(name = "relevance_score", precision = 5, scale = 2)
    private BigDecimal relevanceScore;

    @Column(name = "keyword_score", precision = 5, scale = 2)
    private BigDecimal keywordScore;

    @Column(name = "completeness_score", precision = 5, scale = 2)
    private BigDecimal completenessScore;

    @Column(name = "semantic_relevance_score", precision = 6, scale = 4)
    private BigDecimal semanticRelevanceScore;

    @Column(name = "semantic_relevance_signal", length = 30)
    private String semanticRelevanceSignal;

    @Column(name = "final_score", precision = 5, scale = 2)
    private BigDecimal finalScore;

    @Column(name = "is_follow_up", nullable = false)
    private Boolean isFollowUp = false;

    @Column(name = "include_in_main_average", nullable = false)
    private Boolean includeInMainAverage = true;

    @Column(name = "criteria_scores_json", columnDefinition = "json")
    private String criteriaScoresJson;

    @Column(name = "concept_checks_json", columnDefinition = "json")
    private String conceptChecksJson;

    @Column(name = "evidence_json", columnDefinition = "json")
    private String evidenceJson;

    @Column(name = "strengths_json", columnDefinition = "json")
    private String strengthsJson;

    @Column(name = "improvements_json", columnDefinition = "json")
    private String improvementsJson;

    @Column(name = "communication_feedback_json", columnDefinition = "json")
    private String communicationFeedbackJson;

    @Column(name = "warnings_json", columnDefinition = "json")
    private String warningsJson;

    @Column(name = "model_version", length = 100)
    private String modelVersion;

    @Column(name = "pipeline_version", length = 100)
    private String pipelineVersion;

    @Column(name = "prompt_version", length = 100)
    private String promptVersion;

    @Column(name = "rubric_version", length = 100)
    private String rubricVersion;

    @Column(name = "evaluated_at", nullable = false)
    private LocalDateTime evaluatedAt;

    @Column(name = "created_at", nullable = false, updatable = false)
    private LocalDateTime createdAt;

    @PrePersist
    protected void onCreate() {
        LocalDateTime now = LocalDateTime.now();
        if (this.evaluatedAt == null) {
            this.evaluatedAt = now;
        }
        if (this.createdAt == null) {
            this.createdAt = now;
        }
    }
}
