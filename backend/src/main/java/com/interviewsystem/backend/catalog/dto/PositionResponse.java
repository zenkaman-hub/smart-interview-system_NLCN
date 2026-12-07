package com.interviewsystem.backend.catalog.dto;

import com.interviewsystem.backend.catalog.entity.Position;

import java.time.LocalDateTime;

public record PositionResponse(
        Long id,
        Long fieldId,
        String fieldCode,
        String fieldName,
        String positionCode,
        String positionName,
        String description,
        Boolean isActive,
        LocalDateTime createdAt,
        LocalDateTime updatedAt
) {
    public static PositionResponse from(Position entity) {
        return new PositionResponse(
                entity.getId(),
                entity.getField().getId(),
                entity.getField().getFieldCode(),
                entity.getField().getFieldName(),
                entity.getPositionCode(),
                entity.getPositionName(),
                entity.getDescription(),
                entity.getIsActive(),
                entity.getCreatedAt(),
                entity.getUpdatedAt()
        );
    }
}
