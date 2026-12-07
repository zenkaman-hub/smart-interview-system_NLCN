package com.interviewsystem.backend.question.entity;

import com.interviewsystem.backend.catalog.entity.Position;
import com.interviewsystem.backend.catalog.entity.Topic;
import com.interviewsystem.backend.common.entity.BaseEntity;
import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.FetchType;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.JoinTable;
import jakarta.persistence.ManyToMany;
import jakarta.persistence.Table;
import lombok.Getter;
import lombok.Setter;

import java.math.BigDecimal;
import java.time.LocalDateTime;
import java.util.LinkedHashSet;
import java.util.Set;

@Getter
@Setter
@Entity
@Table(name = "questions")
public class Question extends BaseEntity {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "question_id")
    private Long id;

    @Column(name = "question_code", nullable = false, unique = true, length = 64)
    private String questionCode;

    @Column(name = "question_text", nullable = false, columnDefinition = "TEXT")
    private String questionText;

    @Column(name = "question_type", nullable = false, length = 50)
    private String questionType;

    @Column(name = "difficulty", nullable = false, length = 30)
    private String difficulty;

    @Column(name = "applicable_levels", columnDefinition = "json")
    private String applicableLevels;

    @Column(name = "cognitive_level", length = 50)
    private String cognitiveLevel;

    @Column(name = "intent", columnDefinition = "TEXT")
    private String intent;

    @Column(name = "core_concepts", columnDefinition = "json")
    private String coreConcepts;

    @Column(name = "expected_keywords", columnDefinition = "json")
    private String expectedKeywords;

    @Column(name = "rubric_criteria", columnDefinition = "json")
    private String rubricCriteria;

    @Column(name = "answer_outline", columnDefinition = "TEXT")
    private String answerOutline;

    @Column(name = "follow_up_questions", columnDefinition = "json")
    private String followUpQuestions;

    @Column(name = "quality_score", nullable = false, precision = 5, scale = 2)
    private BigDecimal qualityScore = BigDecimal.ZERO;

    @Column(name = "star_count", nullable = false)
    private Integer starCount = 0;

    @Column(name = "usage_count", nullable = false)
    private Integer usageCount = 0;

    @Column(name = "average_score", nullable = false, precision = 5, scale = 2)
    private BigDecimal averageScore = BigDecimal.ZERO;

    @Column(name = "source_type", nullable = false, length = 50)
    private String sourceType = "MANUAL";

    @Column(name = "source_license", length = 100)
    private String sourceLicense;

    @Column(name = "status", nullable = false, length = 30)
    private String status = "PENDING_REVIEW";

    @Column(name = "suggested_metadata", columnDefinition = "json")
    private String suggestedMetadata;

    @Column(name = "confirmed_metadata", columnDefinition = "json")
    private String confirmedMetadata;

    @Column(name = "contributor_id")
    private Long contributorId;

    @Column(name = "approved_by")
    private Long approvedBy;

    @Column(name = "review_notes", columnDefinition = "TEXT")
    private String reviewNotes;

    @Column(name = "reviewed_at")
    private LocalDateTime reviewedAt;

    @ManyToMany(fetch = FetchType.LAZY)
    @JoinTable(
            name = "question_positions",
            joinColumns = @JoinColumn(name = "question_id"),
            inverseJoinColumns = @JoinColumn(name = "position_id")
    )
    private Set<Position> positions = new LinkedHashSet<>();

    @ManyToMany(fetch = FetchType.LAZY)
    @JoinTable(
            name = "question_topics",
            joinColumns = @JoinColumn(name = "question_id"),
            inverseJoinColumns = @JoinColumn(name = "topic_id")
    )
    private Set<Topic> topics = new LinkedHashSet<>();
}
