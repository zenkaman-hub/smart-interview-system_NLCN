package com.interviewsystem.backend.interview.dto;

import java.math.BigDecimal;
import java.time.LocalDateTime;
import java.util.List;

public record InterviewSessionDetailResponse(
        Long sessionId,
        String sessionMode,
        String title,
        String positionName,
        String interviewTypeName,
        String level,
        String difficulty,
        String status,
        Integer totalQuestions,
        BigDecimal totalScore,
        LocalDateTime startedAt,
        LocalDateTime endedAt,
        LocalDateTime createdAt,
        List<SessionQuestionItemResponse> questions
) {
}
