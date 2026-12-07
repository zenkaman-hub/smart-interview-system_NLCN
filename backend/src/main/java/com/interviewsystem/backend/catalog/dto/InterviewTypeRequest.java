package com.interviewsystem.backend.catalog.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

public record InterviewTypeRequest(
        @NotBlank(message = "typeCode is required")
        @Size(max = 50, message = "typeCode must be at most 50 characters")
        String typeCode,

        @NotBlank(message = "typeName is required")
        @Size(max = 100, message = "typeName must be at most 100 characters")
        String typeName,

        String description,

        Boolean isActive
) {
}
