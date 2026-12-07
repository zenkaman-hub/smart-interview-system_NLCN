package com.interviewsystem.backend.selector.dto;

import com.interviewsystem.backend.question.entity.Question;

import java.util.List;
import java.util.Set;

public record SelectorCandidateRecord(
        Question question,
        List<String> fieldCodes,
        Set<Long> positionIds,
        List<String> positionCodes,
        Set<Long> topicIds,
        List<String> topicCodes,
        List<String> topicNames
) {
}
