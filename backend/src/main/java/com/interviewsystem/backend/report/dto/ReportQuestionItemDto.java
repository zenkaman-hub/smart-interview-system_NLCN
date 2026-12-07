package com.interviewsystem.backend.report.dto;

public record ReportQuestionItemDto(
        Long sessionQuestionId,
        Long questionId,
        Integer sequenceNumber,
        String questionText,
        String topicName,
        String difficulty,
        boolean isFollowUp,
        boolean includeInMainAverage,
        String transcript,
        String audioUrl,
        String gateDecision,
        String gateReason,
        ContentEvaluationDto contentEvaluation,
        DeliveryMetricsDto deliveryMetrics,
        CommunicationFeedbackDto communicationFeedback
) {
}
