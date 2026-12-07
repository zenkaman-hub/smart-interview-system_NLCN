package com.interviewsystem.backend.report.dto;

import java.util.List;

public record CommunicationFeedbackDto(
        String structureFeedback,
        String coherenceFeedback,
        String professionalToneFeedback,
        List<String> evidence
) {
}
