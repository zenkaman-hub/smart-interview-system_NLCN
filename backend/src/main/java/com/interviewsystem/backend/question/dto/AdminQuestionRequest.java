package com.interviewsystem.backend.question.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

import java.math.BigDecimal;
import java.util.List;
import java.util.Map;

public record AdminQuestionRequest(
        @Size(max = 64, message = "questionCode must be at most 64 characters")
        String questionCode,

        @NotBlank(message = "questionText is required")
        @Size(min = 5, max = 4000, message = "questionText must be between 5 and 4000 characters")
        String questionText,

        List<Long> positionIds,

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

        BigDecimal qualityScore,

        String sourceType,

        String sourceLicense,

        String status,

        Map<String, Object> suggestedMetadata,

        Map<String, Object> confirmedMetadata
) {
}
