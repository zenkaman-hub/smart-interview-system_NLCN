package com.interviewsystem.backend.evaluation.dto;

public record SessionStatusResponse(
        Long sessionId,
        String status,
        int evaluatedCount,
        int totalAnswered,
        boolean reportReady
) {
}
