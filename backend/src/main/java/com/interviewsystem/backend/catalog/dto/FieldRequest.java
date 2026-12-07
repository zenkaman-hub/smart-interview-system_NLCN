package com.interviewsystem.backend.catalog.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

public record FieldRequest(
        @NotBlank(message = "fieldCode is required")
        @Size(max = 64, message = "fieldCode must be at most 64 characters")
        String fieldCode,

        @NotBlank(message = "fieldName is required")
        @Size(max = 150, message = "fieldName must be at most 150 characters")
        String fieldName,

        String description,

        Boolean isActive
) {
}
