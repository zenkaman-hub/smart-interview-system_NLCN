package com.interviewsystem.backend.report.entity;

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
@Table(name = "session_reports")
public class SessionReport {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "report_id")
    private Long id;

    @Column(name = "session_id", nullable = false, unique = true)
    private Long sessionId;

    @Column(name = "main_question_average_score", precision = 5, scale = 2)
    private BigDecimal mainQuestionAverageScore;

    @Column(name = "total_questions_answered", nullable = false)
    private Integer totalQuestionsAnswered = 0;

    @Column(name = "overall_feedback", columnDefinition = "TEXT")
    private String overallFeedback;

    @Column(name = "strengths_json", columnDefinition = "json")
    private String strengthsJson;

    @Column(name = "weaknesses_json", columnDefinition = "json")
    private String weaknessesJson;

    @Column(name = "recommendations_json", columnDefinition = "json")
    private String recommendationsJson;

    @Column(name = "topic_breakdown_json", columnDefinition = "json")
    private String topicBreakdownJson;

    @Column(name = "delivery_summary_json", columnDefinition = "json")
    private String deliverySummaryJson;

    @Column(name = "communication_summary", columnDefinition = "TEXT")
    private String communicationSummary;

    @Column(name = "model_version", length = 100)
    private String modelVersion;

    @Column(name = "pipeline_version", length = 100)
    private String pipelineVersion;

    @Column(name = "prompt_version", length = 100)
    private String promptVersion;

    @Column(name = "generated_at", nullable = false)
    private LocalDateTime generatedAt;

    @Column(name = "created_at", nullable = false, updatable = false)
    private LocalDateTime createdAt;

    @PrePersist
    protected void onCreate() {
        LocalDateTime now = LocalDateTime.now();
        if (this.generatedAt == null) {
            this.generatedAt = now;
        }
        if (this.createdAt == null) {
            this.createdAt = now;
        }
    }
}
