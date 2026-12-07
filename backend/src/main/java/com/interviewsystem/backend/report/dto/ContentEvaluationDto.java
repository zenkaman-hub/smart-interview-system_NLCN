package com.interviewsystem.backend.report.dto;

import java.math.BigDecimal;
import java.util.List;

public record ContentEvaluationDto(
        BigDecimal contentScore,
        BigDecimal relevanceScore,
        BigDecimal keywordScore,
        BigDecimal completenessScore,
        BigDecimal finalScore,
        List<CriterionScoreDto> criteriaScores,
        List<ConceptCheckDto> conceptChecks,
        List<String> evidence,
        List<String> strengths,
        List<String> improvements,
        BigDecimal semanticRelevanceScore,
        String semanticRelevanceSignal,
        boolean isFollowUp,
        boolean includeInMainAverage
) {
}
