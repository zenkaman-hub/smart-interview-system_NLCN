package com.interviewsystem.backend.interview.entity;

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
@Table(name = "session_questions")
public class SessionQuestion {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "session_question_id")
    private Long id;

    @Column(name = "session_id", nullable = false)
    private Long sessionId;

    @Column(name = "question_id")
    private Long questionId;

    @Column(name = "parent_session_question_id")
    private Long parentSessionQuestionId;

    @Column(name = "is_follow_up", nullable = false)
    private Boolean isFollowUp = false;

    @Column(name = "include_in_main_average", nullable = false)
    private Boolean includeInMainAverage = true;

    @Column(name = "question_text", nullable = false, columnDefinition = "TEXT")
    private String questionText;

    @Column(name = "question_snapshot", columnDefinition = "json")
    private String questionSnapshot;

    @Column(name = "sequence_number", nullable = false)
    private Integer sequenceNumber;

    @Column(name = "source_type", nullable = false, length = 50)
    private String sourceType;

    @Column(name = "relevance_score", precision = 5, scale = 2)
    private BigDecimal relevanceScore;

    @Column(name = "difficulty_score", precision = 5, scale = 2)
    private BigDecimal difficultyScore;

    @Column(name = "novelty_score", precision = 5, scale = 2)
    private BigDecimal noveltyScore;

    @Column(name = "diversity_score", precision = 5, scale = 2)
    private BigDecimal diversityScore;

    @Column(name = "selection_score", precision = 5, scale = 2)
    private BigDecimal selectionScore;

    @Column(name = "selection_reason", columnDefinition = "TEXT")
    private String selectionReason;

    @Column(name = "created_at", nullable = false, updatable = false)
    private LocalDateTime createdAt;

    @PrePersist
    protected void onCreate() {
        if (this.createdAt == null) {
            this.createdAt = LocalDateTime.now();
        }
    }
}
