package com.interviewsystem.backend.catalog.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;

public record PositionRequest(
        @NotNull(message = "fieldId is required")
        Long fieldId,

        @NotBlank(message = "positionCode is required")
        @Size(max = 64, message = "positionCode must be at most 64 characters")
        String positionCode,

        @NotBlank(message = "positionName is required")
        @Size(max = 150, message = "positionName must be at most 150 characters")
        String positionName,

        String description,

        Boolean isActive
) {
}
