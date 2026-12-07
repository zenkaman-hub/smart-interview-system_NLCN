package com.interviewsystem.backend.selector.dto;

import java.math.BigDecimal;

public record SelectedCandidate(
        SelectorCandidateRecord candidate,
        String primaryTopicName,
        String primaryTopicCode,
        BigDecimal relevanceScore,
        BigDecimal difficultyScore,
        BigDecimal noveltyScore,
        BigDecimal diversityScore,
        BigDecimal selectionScore,
        String selectionReason
) {
}
