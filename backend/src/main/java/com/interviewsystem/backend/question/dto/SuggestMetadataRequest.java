package com.interviewsystem.backend.question.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

public record SuggestMetadataRequest(
        @NotBlank(message = "questionText is required")
        @Size(min = 5, max = 4000, message = "questionText must be between 5 and 4000 characters")
        String questionText,

        String positionCode,

        String topicCode,

        String model
) {
}
