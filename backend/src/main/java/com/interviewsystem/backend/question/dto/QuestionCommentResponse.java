package com.interviewsystem.backend.question.dto;

import java.time.LocalDateTime;

public record QuestionCommentResponse(
        Long id,
        Long questionId,
        Long userId,
        String authorName,
        String content,
        boolean canDelete,
        LocalDateTime createdAt
) {
}
