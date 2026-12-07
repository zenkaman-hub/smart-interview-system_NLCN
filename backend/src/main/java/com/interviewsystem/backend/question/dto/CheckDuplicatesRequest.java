package com.interviewsystem.backend.question.dto;

import jakarta.validation.constraints.DecimalMax;
import jakarta.validation.constraints.DecimalMin;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

public record CheckDuplicatesRequest(
        String questionId,

        @NotBlank(message = "questionText is required")
        @Size(max = 4000, message = "questionText must be at most 4000 characters")
        String questionText,

        @Min(value = 1, message = "topK must be at least 1")
        @Max(value = 50, message = "topK must be at most 50")
        Integer topK,

        @DecimalMin(value = "0.0", message = "minSimilarity must be >= 0.0")
        @DecimalMax(value = "1.0", message = "minSimilarity must be <= 1.0")
        Double minSimilarity
) {
}
