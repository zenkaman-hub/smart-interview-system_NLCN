package com.interviewsystem.backend.selector.dto;

import com.interviewsystem.backend.catalog.entity.InterviewTopic;
import com.interviewsystem.backend.catalog.entity.InterviewType;
import com.interviewsystem.backend.catalog.entity.Position;
import com.interviewsystem.backend.catalog.entity.Topic;
import com.interviewsystem.backend.cv.entity.Cv;

import java.util.List;
import java.util.Map;

public record SelectorContext(
        Position position,
        InterviewType interviewType,
        List<Topic> requestedTopics,
        List<InterviewTopic> positionTopics,
        Map<String, Topic> topicByCode,
        Cv cv,
        List<SelectorCandidateRecord> approvedCandidates,
        List<String> previouslyAskedCodes
) {
}
