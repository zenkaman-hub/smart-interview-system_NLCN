package com.interviewsystem.backend.report.dto;

import java.math.BigDecimal;

public record CriterionScoreDto(
        String criterionKey,
        String criterionName,
        Integer score0To4,
        BigDecimal score0To100,
        BigDecimal weight,
        String justification
) {
}
