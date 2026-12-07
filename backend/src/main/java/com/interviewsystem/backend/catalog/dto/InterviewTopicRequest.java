package com.interviewsystem.backend.catalog.dto;

import jakarta.validation.constraints.DecimalMin;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotNull;

import java.math.BigDecimal;

public record InterviewTopicRequest(
        @NotNull(message = "positionId is required")
        Long positionId,

        @NotNull(message = "topicId is required")
        Long topicId,

        @DecimalMin(value = "0.01", message = "weight must be greater than 0")
        BigDecimal weight,

        @Min(value = 0, message = "minQuestions must be >= 0")
        Integer minQuestions,

        @Min(value = 1, message = "maxQuestions must be >= 1")
        Integer maxQuestions,

        Boolean isActive
) {
}
