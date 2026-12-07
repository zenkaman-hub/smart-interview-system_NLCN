package com.interviewsystem.backend.selector.dto;

public record TopicAllocation(
        Long topicId,
        String topicCode,
        int requestedQuestions,
        int finalQuestions,
        String reason
) {
}
