package com.interviewsystem.backend.evaluation.dto;

public record SessionCompleteResponse(
        Long sessionId,
        String status
) {
}
