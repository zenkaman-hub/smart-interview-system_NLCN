package com.interviewsystem.backend.answer.entity;

import com.interviewsystem.backend.common.entity.BaseEntity;
import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

import java.math.BigDecimal;

@Getter
@Setter
@NoArgsConstructor
@Entity
@Table(name = "transcripts")
public class Transcript extends BaseEntity {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "transcript_id")
    private Long id;

    @Column(name = "answer_id", nullable = false, unique = true)
    private Long answerId;

    @Column(name = "raw_text", columnDefinition = "LONGTEXT")
    private String rawText;

    @Column(name = "edited_text", columnDefinition = "LONGTEXT")
    private String editedText;

    @Column(name = "language", length = 16)
    private String language;

    @Column(name = "confidence", precision = 5, scale = 4)
    private BigDecimal confidence;

    @Column(name = "segments_json", columnDefinition = "json")
    private String segmentsJson;

    @Column(name = "model_version", length = 100)
    private String modelVersion;
}
