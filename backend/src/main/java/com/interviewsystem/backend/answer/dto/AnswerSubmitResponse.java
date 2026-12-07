package com.interviewsystem.backend.answer.dto;

public record AnswerSubmitResponse(
        Long answerId,
        Long sessionQuestionId,
        String transcriptText
) {
}
