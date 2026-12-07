package com.interviewsystem.backend.answer.entity;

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
@Table(name = "audio_analysis")
public class AudioAnalysis {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "audio_analysis_id")
    private Long id;

    @Column(name = "answer_id", nullable = false, unique = true)
    private Long answerId;

    @Column(name = "available", nullable = false)
    private Boolean available = false;

    @Column(name = "audio_duration_sec", precision = 10, scale = 2)
    private BigDecimal audioDurationSec;

    @Column(name = "speech_duration_sec", precision = 10, scale = 2)
    private BigDecimal speechDurationSec;

    @Column(name = "silence_ratio", precision = 6, scale = 4)
    private BigDecimal silenceRatio;

    @Column(name = "speaking_rate_wpm", precision = 8, scale = 2)
    private BigDecimal speakingRateWpm;

    @Column(name = "long_pause_count")
    private Integer longPauseCount = 0;

    @Column(name = "long_pause_duration_sec", precision = 10, scale = 2)
    private BigDecimal longPauseDurationSec;

    @Column(name = "filler_word_count")
    private Integer fillerWordCount = 0;

    @Column(name = "filler_word_ratio", precision = 6, scale = 4)
    private BigDecimal fillerWordRatio;

    @Column(name = "pitch_mean_hz", precision = 10, scale = 2)
    private BigDecimal pitchMeanHz;

    @Column(name = "pitch_std_hz", precision = 10, scale = 2)
    private BigDecimal pitchStdHz;

    @Column(name = "rms_mean", precision = 10, scale = 6)
    private BigDecimal rmsMean;

    @Column(name = "rms_std", precision = 10, scale = 6)
    private BigDecimal rmsStd;

    @Column(name = "observations_json", columnDefinition = "json")
    private String observationsJson;

    @Column(name = "raw_metrics_json", columnDefinition = "json")
    private String rawMetricsJson;

    @Column(name = "created_at", nullable = false, updatable = false)
    private LocalDateTime createdAt;

    @PrePersist
    protected void onCreate() {
        if (this.createdAt == null) {
            this.createdAt = LocalDateTime.now();
        }
    }
}
