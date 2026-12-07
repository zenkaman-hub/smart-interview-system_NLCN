package com.interviewsystem.backend.report.dto;

import java.math.BigDecimal;
import java.time.LocalDateTime;

public record HistoryItemResponse(
        Long sessionId,
        String sessionMode,
        String title,
        String positionName,
        String level,
        String difficulty,
        String status,
        Integer totalQuestions,
        BigDecimal totalScore,
        LocalDateTime startedAt,
        LocalDateTime endedAt,
        LocalDateTime createdAt
) {
}
