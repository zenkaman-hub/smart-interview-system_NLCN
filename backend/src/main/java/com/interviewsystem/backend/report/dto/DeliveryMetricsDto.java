package com.interviewsystem.backend.report.dto;

import java.math.BigDecimal;
import java.util.List;

public record DeliveryMetricsDto(
        boolean available,
        BigDecimal wpm,
        BigDecimal audioDurationSec,
        BigDecimal speechDurationSec,
        BigDecimal silenceRatio,
        Integer longPauseCount,
        BigDecimal longPauseDurationSec,
        Integer fillerWordCount,
        BigDecimal fillerWordRatio,
        BigDecimal pitchMeanHz,
        BigDecimal pitchStdHz,
        BigDecimal rmsMean,
        BigDecimal rmsStd,
        List<String> observations
) {
}
