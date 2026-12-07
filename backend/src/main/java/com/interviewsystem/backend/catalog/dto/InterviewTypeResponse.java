package com.interviewsystem.backend.catalog.dto;

import com.interviewsystem.backend.catalog.entity.InterviewType;

import java.time.LocalDateTime;

public record InterviewTypeResponse(
        Long id,
        String typeCode,
        String typeName,
        String description,
        Boolean isActive,
        LocalDateTime createdAt,
        LocalDateTime updatedAt
) {
    public static InterviewTypeResponse from(InterviewType entity) {
        return new InterviewTypeResponse(
                entity.getId(),
                entity.getTypeCode(),
                entity.getTypeName(),
                entity.getDescription(),
                entity.getIsActive(),
                entity.getCreatedAt(),
                entity.getUpdatedAt()
        );
    }
}
