package com.interviewsystem.backend.report.dto;

import java.math.BigDecimal;
import java.time.LocalDateTime;
import java.util.List;
import java.util.Map;

public record SessionReportResponse(
        Long sessionId,
        String sessionMode,
        String title,
        String positionName,
        String level,
        String interviewTypeName,
        BigDecimal mainQuestionAverageScore,
        int totalQuestionsAnswered,
        int totalQuestions,
        Long durationSeconds,
        String overallFeedback,
        List<String> strengths,
        List<String> weaknesses,
        List<String> recommendations,
        List<TopicBreakdownItemDto> topicBreakdown,
        Map<String, Object> deliverySummary,
        String communicationSummary,
        LocalDateTime generatedAt,
        List<ReportQuestionItemDto> items
) {
}
