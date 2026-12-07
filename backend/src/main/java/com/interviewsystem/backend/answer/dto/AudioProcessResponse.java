package com.interviewsystem.backend.answer.dto;

import com.fasterxml.jackson.annotation.JsonInclude;

import java.math.BigDecimal;
import java.util.List;
import java.util.Map;

@JsonInclude(JsonInclude.Include.NON_NULL)
public record AudioProcessResponse(
        Long answerId,
        TranscriptDto transcript,
        DeliveryMetricsDto deliveryMetrics,
        String warning
) {
    @JsonInclude(JsonInclude.Include.NON_NULL)
    public record TranscriptDto(
            String rawText,
            String editedText,
            String language,
            BigDecimal confidence,
            List<Map<String, Object>> segments,
            String modelVersion
    ) {
    }

    @JsonInclude(JsonInclude.Include.NON_NULL)
    public record DeliveryMetricsDto(
            Boolean available,
            BigDecimal audioDurationSec,
            BigDecimal speechDurationSec,
            BigDecimal silenceRatio,
            BigDecimal speakingRateWpm,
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
}
