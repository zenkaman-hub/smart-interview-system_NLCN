package com.interviewsystem.backend.question.dto;

import java.time.LocalDateTime;
import java.util.List;

public record QuestionBrowseResponse(
        Long id,
        String questionCode,
        String questionText,
        String questionType,
        String difficulty,
        List<String> applicableLevels,
        String cognitiveLevel,
        String intent,
        List<String> coreConcepts,
        List<String> expectedKeywords,
        String answerOutline,
        List<Long> positionIds,
        List<String> positionNames,
        List<Long> topicIds,
        List<String> topicNames,
        Integer usageCount,
        int starCount,
        boolean starredByMe,
        Long commentCount,
        LocalDateTime createdAt
) {
}
