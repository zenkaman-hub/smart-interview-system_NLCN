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
@Table(name = "answers")
public class Answer extends BaseEntity {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "answer_id")
    private Long id;

    @Column(name = "session_question_id", nullable = false, unique = true)
    private Long sessionQuestionId;

    @Column(name = "audio_path", length = 500)
    private String audioPath;

    @Column(name = "audio_mime_type", length = 100)
    private String audioMimeType;

    @Column(name = "duration_sec", precision = 10, scale = 2)
    private BigDecimal durationSec;

    @Column(name = "submitted_text", columnDefinition = "LONGTEXT")
    private String submittedText;
}
