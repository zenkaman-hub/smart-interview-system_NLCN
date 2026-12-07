package com.interviewsystem.backend.question.dto;

public record QuestionStarResponse(
        Long questionId,
        boolean starred,
        int starCount
) {
}
