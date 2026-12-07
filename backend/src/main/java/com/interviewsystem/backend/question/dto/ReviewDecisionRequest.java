package com.interviewsystem.backend.question.dto;

import jakarta.validation.constraints.NotBlank;

public record ReviewDecisionRequest(
        @NotBlank(message = "decision is required")
        String decision,

        String notes
) {
}
