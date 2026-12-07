package com.interviewsystem.backend.catalog.dto;

import com.interviewsystem.backend.catalog.entity.InterviewTopic;

import java.math.BigDecimal;
import java.time.LocalDateTime;

public record InterviewTopicResponse(
        Long id,
        Long positionId,
        String positionCode,
        String positionName,
        Long topicId,
        String topicCode,
        String topicName,
        BigDecimal weight,
        Integer minQuestions,
        Integer maxQuestions,
        Boolean isActive,
        LocalDateTime createdAt,
        LocalDateTime updatedAt
) {
    public static InterviewTopicResponse from(InterviewTopic entity) {
        return new InterviewTopicResponse(
                entity.getId(),
                entity.getPosition().getId(),
                entity.getPosition().getPositionCode(),
                entity.getPosition().getPositionName(),
                entity.getTopic().getId(),
                entity.getTopic().getTopicCode(),
                entity.getTopic().getTopicName(),
                entity.getWeight(),
                entity.getMinQuestions(),
                entity.getMaxQuestions(),
                entity.getIsActive(),
                entity.getCreatedAt(),
                entity.getUpdatedAt()
        );
    }
}
