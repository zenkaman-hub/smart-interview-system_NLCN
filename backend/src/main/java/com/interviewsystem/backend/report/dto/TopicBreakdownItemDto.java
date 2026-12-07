package com.interviewsystem.backend.report.dto;

import java.math.BigDecimal;

public record TopicBreakdownItemDto(
        String topicName,
        BigDecimal averageScore,
        int questionCount
) {
}
