package com.interviewsystem.backend.catalog.dto;

import com.interviewsystem.backend.catalog.entity.Topic;

import java.time.LocalDateTime;

public record TopicResponse(
        Long id,
        String topicCode,
        String topicName,
        String category,
        String description,
        Boolean isActive,
        LocalDateTime createdAt,
        LocalDateTime updatedAt
) {
    public static TopicResponse from(Topic entity) {
        return new TopicResponse(
                entity.getId(),
                entity.getTopicCode(),
                entity.getTopicName(),
                entity.getCategory(),
                entity.getDescription(),
                entity.getIsActive(),
                entity.getCreatedAt(),
                entity.getUpdatedAt()
        );
    }
}
