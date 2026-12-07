package com.interviewsystem.backend.catalog.dto;

import com.interviewsystem.backend.catalog.entity.Field;

import java.time.LocalDateTime;

public record FieldResponse(
        Long id,
        String fieldCode,
        String fieldName,
        String description,
        Boolean isActive,
        LocalDateTime createdAt,
        LocalDateTime updatedAt
) {
    public static FieldResponse from(Field entity) {
        return new FieldResponse(
                entity.getId(),
                entity.getFieldCode(),
                entity.getFieldName(),
                entity.getDescription(),
                entity.getIsActive(),
                entity.getCreatedAt(),
                entity.getUpdatedAt()
        );
    }
}
