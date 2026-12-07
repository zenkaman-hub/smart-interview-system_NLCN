package com.interviewsystem.backend.question.service;

import com.interviewsystem.backend.aiintegration.FastApiClient;
import com.interviewsystem.backend.catalog.entity.Position;
import com.interviewsystem.backend.catalog.entity.Topic;
import com.interviewsystem.backend.catalog.repository.PositionRepository;
import com.interviewsystem.backend.catalog.repository.TopicRepository;
import com.interviewsystem.backend.common.exception.AppException;
import com.interviewsystem.backend.common.exception.ErrorCode;
import com.interviewsystem.backend.common.security.SecurityUtils;
import com.interviewsystem.backend.question.dto.CheckDuplicatesRequest;
import com.interviewsystem.backend.question.dto.ContributeQuestionRequest;
import com.interviewsystem.backend.question.dto.QuestionResponse;
import com.interviewsystem.backend.question.dto.SuggestMetadataRequest;
import com.interviewsystem.backend.question.entity.Question;
import com.interviewsystem.backend.question.entity.QuestionModerationLog;
import com.interviewsystem.backend.question.repository.QuestionModerationLogRepository;
import com.interviewsystem.backend.question.repository.QuestionRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;

@Service
@RequiredArgsConstructor
public class QuestionContributionService {

    private final FastApiClient fastApiClient;
    private final QuestionRepository questionRepository;
    private final QuestionModerationLogRepository moderationLogRepository;
    private final PositionRepository positionRepository;
    private final TopicRepository topicRepository;
    private final QuestionJsonHelper jsonHelper;
    private final QuestionMapper questionMapper;

    /**
     * Proxies metadata suggestion to FastAPI. Executed OUTSIDE any database transaction.
     */
    public Map<String, Object> suggestMetadata(SuggestMetadataRequest req) {
        Map<String, Object> payload = new LinkedHashMap<>();
        payload.put("question_text", req.questionText().trim());
        if (req.positionCode() != null && !req.positionCode().isBlank()) {
            payload.put("position", req.positionCode().trim());
        }
        if (req.topicCode() != null && !req.topicCode().isBlank()) {
            payload.put("topic", req.topicCode().trim());
        }
        if (req.model() != null && !req.model().isBlank()) {
            payload.put("model", req.model().trim());
        }
        Map<String, Object> envelope = fastApiClient.suggestMetadata(payload);
        return fastApiClient.extractData(envelope);
    }

    /**
     * Proxies semantic duplicate detection to FastAPI. Executed OUTSIDE any database transaction.
     */
    public Map<String, Object> checkDuplicates(CheckDuplicatesRequest req) {
        Map<String, Object> payload = new LinkedHashMap<>();
        payload.put("question_text", req.questionText().trim());
        if (req.questionId() != null && !req.questionId().isBlank()) {
            payload.put("question_id", req.questionId().trim());
        }
        payload.put("top_k", req.topK() != null ? req.topK() : 5);
        if (req.minSimilarity() != null) {
            payload.put("min_similarity", req.minSimilarity());
        }
        Map<String, Object> envelope = fastApiClient.checkDuplicates(payload);
        return fastApiClient.extractData(envelope);
    }

    /**
     * Submits a community-contributed question per DEC-005.
     * Always creates status=PENDING_REVIEW and sourceType=COMMUNITY.
     */
    @Transactional
    public QuestionResponse contribute(ContributeQuestionRequest req) {
        Long contributorId = SecurityUtils.currentUserId();

        Set<Position> positions = resolvePositions(req.positionIds());
        Set<Topic> topics = resolveTopics(req.topicIds());

        Question question = new Question();
        question.setQuestionCode(generateCommunityQuestionCode());
        question.setQuestionText(req.questionText().trim());
        question.setQuestionType(req.questionType().trim().toUpperCase());
        question.setDifficulty(req.difficulty().trim().toUpperCase());
        question.setApplicableLevels(jsonHelper.toJson(req.applicableLevels()));
        question.setCognitiveLevel(trimUpperOrNull(req.cognitiveLevel()));
        question.setIntent(trimToNull(req.intent()));
        question.setCoreConcepts(jsonHelper.toJson(req.coreConcepts()));
        question.setExpectedKeywords(jsonHelper.toJson(req.expectedKeywords()));
        question.setRubricCriteria(jsonHelper.toJson(req.rubricCriteria()));
        question.setAnswerOutline(trimToNull(req.answerOutline()));
        question.setFollowUpQuestions(jsonHelper.toJson(req.followUpQuestions()));
        question.setSuggestedMetadata(jsonHelper.toJson(req.suggestedMetadata()));
        question.setConfirmedMetadata(jsonHelper.toJson(req.confirmedMetadata()));
        question.setSourceType("COMMUNITY");
        question.setStatus("PENDING_REVIEW");
        question.setContributorId(contributorId);
        question.setPositions(positions);
        question.setTopics(topics);

        Question saved = questionRepository.save(question);

        QuestionModerationLog log = new QuestionModerationLog();
        log.setQuestion(saved);
        log.setReviewerId(contributorId);
        log.setAction("SUBMITTED");
        log.setPreviousStatus(null);
        log.setNewStatus("PENDING_REVIEW");
        log.setNotes("Community question submitted for moderation review");
        log.setDuplicateWarning(jsonHelper.toJson(req.duplicateWarning()));
        moderationLogRepository.save(log);

        return questionMapper.toResponse(saved);
    }

    @Transactional(readOnly = true)
    public List<QuestionResponse> getMyContributions() {
        Long contributorId = SecurityUtils.currentUserId();
        return questionRepository.findByContributorIdOrderByCreatedAtDesc(contributorId)
                .stream()
                .map(questionMapper::toResponse)
                .toList();
    }

    private Set<Position> resolvePositions(List<Long> positionIds) {
        List<Position> found = positionRepository.findAllById(positionIds);
        if (found.size() != new LinkedHashSet<>(positionIds).size()) {
            throw new AppException(ErrorCode.RESOURCE_NOT_FOUND, "One or more positionIds were not found");
        }
        return new LinkedHashSet<>(found);
    }

    private Set<Topic> resolveTopics(List<Long> topicIds) {
        List<Topic> found = topicRepository.findAllById(topicIds);
        if (found.size() != new LinkedHashSet<>(topicIds).size()) {
            throw new AppException(ErrorCode.RESOURCE_NOT_FOUND, "One or more topicIds were not found");
        }
        return new LinkedHashSet<>(found);
    }

    private String generateCommunityQuestionCode() {
        for (int i = 0; i < 5; i++) {
            String candidate = "COMM_" + UUID.randomUUID().toString().replace("-", "").substring(0, 8).toUpperCase();
            if (!questionRepository.existsByQuestionCode(candidate)) {
                return candidate;
            }
        }
        return "COMM_" + UUID.randomUUID().toString().replace("-", "").substring(0, 12).toUpperCase();
    }

    private String trimToNull(String value) {
        if (value == null) {
            return null;
        }
        String trimmed = value.trim();
        return trimmed.isEmpty() ? null : trimmed;
    }

    private String trimUpperOrNull(String value) {
        String trimmed = trimToNull(value);
        return trimmed != null ? trimmed.toUpperCase() : null;
    }
}
