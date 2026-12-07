package com.interviewsystem.backend.report.dto;

import java.math.BigDecimal;
import java.util.List;

public record ProgressResponse(
        int totalSessions,
        BigDecimal averageScore,
        BigDecimal bestScore,
        int practiceStreakDays,
        List<TrendItem> trend,
        List<TopicBreakdownItemDto> topicMastery,
        List<String> weakestTopics
) {
    public record TrendItem(
            Long sessionId,
            String date,
            BigDecimal score,
            String title,
            String positionName
    ) {
    }
}
