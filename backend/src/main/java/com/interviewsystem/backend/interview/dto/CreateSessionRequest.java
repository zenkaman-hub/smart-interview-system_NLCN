package com.interviewsystem.backend.interview.dto;

import jakarta.validation.Valid;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.Size;

import java.util.List;

public record CreateSessionRequest(
        String sessionMode,

        Long positionId,

        Long interviewTypeId,

        String level,

        String difficulty,

        @Min(value = 1, message = "Total questions must be at least 1")
        @Max(value = 20, message = "Total questions must not exceed 20")
        Integer totalQuestions,

        @Min(value = 1, message = "Duration must be at least 1 minute")
        @Max(value = 180, message = "Duration must not exceed 180 minutes")
        Integer durationMinutes,

        Long cvId,

        List<Long> topicIds,

        Boolean autoTopicDistribution,

        @Size(max = 6000, message = "JD text must not exceed 6000 characters")
        String jdText,

        @Size(max = 255, message = "Session title must not exceed 255 characters")
        String title,

        @Valid
        List<CustomQuestionInput> customQuestions
) {
}
