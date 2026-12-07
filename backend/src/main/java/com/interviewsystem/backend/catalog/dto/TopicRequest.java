package com.interviewsystem.backend.catalog.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

public record TopicRequest(
        @NotBlank(message = "topicCode is required")
        @Size(max = 64, message = "topicCode must be at most 64 characters")
        String topicCode,

        @NotBlank(message = "topicName is required")
        @Size(max = 150, message = "topicName must be at most 150 characters")
        String topicName,

        @Size(max = 64, message = "category must be at most 64 characters")
        String category,

        String description,

        Boolean isActive
) {
}
