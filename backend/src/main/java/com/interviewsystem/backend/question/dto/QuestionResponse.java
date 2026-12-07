package com.interviewsystem.backend.question.dto;

import java.math.BigDecimal;
import java.time.LocalDateTime;
import java.util.List;
import java.util.Map;

public record QuestionResponse(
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
        List<String> rubricCriteria,
        String answerOutline,
        List<String> followUpQuestions,
        BigDecimal qualityScore,
        Integer usageCount,
        BigDecimal averageScore,
        String sourceType,
        String sourceLicense,
        String status,
        Map<String, Object> suggestedMetadata,
        Map<String, Object> confirmedMetadata,
        Long contributorId,
        Long approvedBy,
        String reviewNotes,
        LocalDateTime reviewedAt,
        List<PositionSummary> positions,
        List<TopicSummary> topics,
        LocalDateTime createdAt,
        LocalDateTime updatedAt
) {
    public record PositionSummary(Long id, String positionCode, String positionName) {
    }

    public record TopicSummary(Long id, String topicCode, String topicName) {
    }
}
