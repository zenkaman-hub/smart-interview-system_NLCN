package com.interviewsystem.backend.question.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotEmpty;
import jakarta.validation.constraints.Size;

import java.util.List;
import java.util.Map;

public record ContributeQuestionRequest(
        @NotBlank(message = "questionText is required")
        @Size(min = 5, max = 4000, message = "questionText must be between 5 and 4000 characters")
        String questionText,

        @NotEmpty(message = "At least one positionId is required")
        List<Long> positionIds,

        @NotEmpty(message = "At least one topicId is required")
        List<Long> topicIds,

        @NotBlank(message = "questionType is required")
        String questionType,

        @NotBlank(message = "difficulty is required")
        String difficulty,

        List<String> applicableLevels,

        String cognitiveLevel,

        String intent,

        List<String> coreConcepts,

        List<String> expectedKeywords,

        List<String> rubricCriteria,

        String answerOutline,

        List<String> followUpQuestions,

        Map<String, Object> suggestedMetadata,

        Map<String, Object> confirmedMetadata,

        Map<String, Object> duplicateWarning
) {
}
