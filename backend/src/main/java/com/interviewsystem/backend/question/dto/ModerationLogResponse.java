package com.interviewsystem.backend.question.dto;

import java.time.LocalDateTime;
import java.util.Map;

public record ModerationLogResponse(
        Long id,
        Long questionId,
        Long reviewerId,
        String action,
        String previousStatus,
        String newStatus,
        String notes,
        Map<String, Object> duplicateWarning,
        LocalDateTime createdAt
) {
}
