package com.interviewsystem.backend.selector.dto;

import com.interviewsystem.backend.catalog.entity.InterviewType;
import com.interviewsystem.backend.catalog.entity.Position;

import java.util.List;

public record SelectionResult(
        Position position,
        InterviewType interviewType,
        List<SelectedCandidate> selectedCandidates,
        List<TopicAllocation> topicAllocations,
        boolean usedFallback
) {
}
