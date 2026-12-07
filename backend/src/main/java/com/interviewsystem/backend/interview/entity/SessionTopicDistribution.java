package com.interviewsystem.backend.interview.entity;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.PrePersist;
import jakarta.persistence.Table;
import jakarta.persistence.UniqueConstraint;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

import java.time.LocalDateTime;

@Getter
@Setter
@NoArgsConstructor
@Entity
@Table(
        name = "session_topic_distributions",
        uniqueConstraints = @UniqueConstraint(
                name = "uk_session_distribution",
                columnNames = {"session_id", "topic_id"}
        )
)
public class SessionTopicDistribution {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "distribution_id")
    private Long id;

    @Column(name = "session_id", nullable = false)
    private Long sessionId;

    @Column(name = "topic_id", nullable = false)
    private Long topicId;

    @Column(name = "requested_questions", nullable = false)
    private Integer requestedQuestions;

    @Column(name = "final_questions", nullable = false)
    private Integer finalQuestions;

    @Column(name = "llm_reason", columnDefinition = "TEXT")
    private String llmReason;

    @Column(name = "created_at", nullable = false, updatable = false)
    private LocalDateTime createdAt;

    @PrePersist
    protected void onCreate() {
        if (this.createdAt == null) {
            this.createdAt = LocalDateTime.now();
        }
    }
}
