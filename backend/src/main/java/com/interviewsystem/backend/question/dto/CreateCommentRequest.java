package com.interviewsystem.backend.question.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

public record CreateCommentRequest(
        @NotBlank(message = "Comment content is required")
        @Size(min = 2, max = 2000, message = "Comment content must be between 2 and 2000 characters")
        String content
) {
}
