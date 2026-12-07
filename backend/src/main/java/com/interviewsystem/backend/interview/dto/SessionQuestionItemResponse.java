package com.interviewsystem.backend.interview.dto;

public record SessionQuestionItemResponse(
        Long sessionQuestionId,
        Long questionId,
        Long parentSessionQuestionId,
        Boolean isFollowUp,
        Boolean includeInMainAverage,
        String questionText,
        Integer sequenceNumber,
        String sourceType,
        String topicName,
        String difficulty,
        String questionType,
        Boolean hasFollowUpAvailable,
        Boolean answered,
        String transcriptText
) {
}
