package com.interviewsystem.backend.report.dto;

import java.math.BigDecimal;
import java.util.List;

public record DashboardSummaryResponse(
        int totalSessions,
        BigDecimal averageScore,
        int totalQuestionsAnswered,
        List<HistoryItemResponse> recentSessions,
        List<SkillBar> skillBars,
        List<RecommendedTopic> recommendedTopics
) {
    public record SkillBar(
            String name,
            BigDecimal score
    ) {
    }

    public record RecommendedTopic(
            String topicName,
            BigDecimal averageScore,
            String reason
    ) {
    }
}
