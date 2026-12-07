package com.interviewsystem.backend.question.service;

import com.interviewsystem.backend.question.dto.ModerationLogResponse;
import com.interviewsystem.backend.question.dto.QuestionResponse;
import com.interviewsystem.backend.question.entity.Question;
import com.interviewsystem.backend.question.entity.QuestionModerationLog;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Component;

import java.util.Comparator;
import java.util.List;

@Component
@RequiredArgsConstructor
public class QuestionMapper {

    private final QuestionJsonHelper jsonHelper;

    public QuestionResponse toResponse(Question q) {
        List<QuestionResponse.PositionSummary> positions = q.getPositions().stream()
                .map(p -> new QuestionResponse.PositionSummary(p.getId(), p.getPositionCode(), p.getPositionName()))
                .sorted(Comparator.comparing(QuestionResponse.PositionSummary::positionName))
                .toList();

        List<QuestionResponse.TopicSummary> topics = q.getTopics().stream()
                .map(t -> new QuestionResponse.TopicSummary(t.getId(), t.getTopicCode(), t.getTopicName()))
                .sorted(Comparator.comparing(QuestionResponse.TopicSummary::topicName))
                .toList();

        return new QuestionResponse(
                q.getId(),
                q.getQuestionCode(),
                q.getQuestionText(),
                q.getQuestionType(),
                q.getDifficulty(),
                jsonHelper.toStringList(q.getApplicableLevels()),
                q.getCognitiveLevel(),
                q.getIntent(),
                jsonHelper.toStringList(q.getCoreConcepts()),
                jsonHelper.toStringList(q.getExpectedKeywords()),
                jsonHelper.toStringList(q.getRubricCriteria()),
                q.getAnswerOutline(),
                jsonHelper.toStringList(q.getFollowUpQuestions()),
                q.getQualityScore(),
                q.getUsageCount(),
                q.getAverageScore(),
                q.getSourceType(),
                q.getSourceLicense(),
                q.getStatus(),
                jsonHelper.toMap(q.getSuggestedMetadata()),
                jsonHelper.toMap(q.getConfirmedMetadata()),
                q.getContributorId(),
                q.getApprovedBy(),
                q.getReviewNotes(),
                q.getReviewedAt(),
                positions,
                topics,
                q.getCreatedAt(),
                q.getUpdatedAt()
        );
    }

    public ModerationLogResponse toLogResponse(QuestionModerationLog log) {
        return new ModerationLogResponse(
                log.getId(),
                log.getQuestion().getId(),
                log.getReviewerId(),
                log.getAction(),
                log.getPreviousStatus(),
                log.getNewStatus(),
                log.getNotes(),
                jsonHelper.toMap(log.getDuplicateWarning()),
                log.getCreatedAt()
        );
    }
}
