package com.interviewsystem.backend.answer.dto;

import jakarta.validation.constraints.DecimalMin;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;

import java.math.BigDecimal;

public record SubmitAnswerRequest(
        @NotNull(message = "transcriptText is required")
        @Size(max = 15000, message = "transcriptText must not exceed 15000 characters")
        String transcriptText,

        @DecimalMin(value = "0.0", message = "durationSec must be non-negative")
        BigDecimal durationSec
) {
}
