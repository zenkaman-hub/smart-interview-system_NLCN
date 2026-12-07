package com.interviewsystem.backend.interview.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

import java.util.List;

public record CustomQuestionInput(
        @NotBlank(message = "Question text is required")
        @Size(max = 4000, message = "Question text must not exceed 4000 characters")
        String questionText,

        String questionType,

        String difficulty,

        @Size(max = 150, message = "Topic name must not exceed 150 characters")
        String topicName,

        List<String> coreConcepts,

        List<String> expectedKeywords,

        List<String> rubricCriteria,

        String answerOutline,

        List<String> followUpQuestions
) {
}
