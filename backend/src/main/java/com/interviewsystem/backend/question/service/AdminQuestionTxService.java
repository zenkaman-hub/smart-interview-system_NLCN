package com.interviewsystem.backend.question.service;

import com.interviewsystem.backend.catalog.entity.Position;
import com.interviewsystem.backend.catalog.entity.Topic;
import com.interviewsystem.backend.catalog.repository.PositionRepository;
import com.interviewsystem.backend.catalog.repository.TopicRepository;
import com.interviewsystem.backend.common.dto.PageResponse;
import com.interviewsystem.backend.common.exception.AppException;
import com.interviewsystem.backend.common.exception.ErrorCode;
import com.interviewsystem.backend.common.security.SecurityUtils;
import com.interviewsystem.backend.question.dto.AdminQuestionRequest;
import com.interviewsystem.backend.question.dto.QuestionResponse;
import com.interviewsystem.backend.question.entity.Question;
import com.interviewsystem.backend.question.repository.QuestionRepository;
import jakarta.persistence.criteria.Join;
import jakarta.persistence.criteria.JoinType;
import jakarta.persistence.criteria.Predicate;
import lombok.RequiredArgsConstructor;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Set;
import java.util.UUID;

@Service
@RequiredArgsConstructor
public class AdminQuestionTxService {

    private final QuestionRepository questionRepository;
    private final PositionRepository positionRepository;
    private final TopicRepository topicRepository;
    private final QuestionJsonHelper jsonHelper;
    private final QuestionMapper questionMapper;

    public record MutationResult(
            QuestionResponse response,
            String previousStatus,
            QuestionEmbeddingSyncService.SyncPayload syncPayload
    ) {
    }

    @Transactional(readOnly = true)
    public PageResponse<QuestionResponse> listQuestions(
            String status,
            Long positionId,
            Long topicId,
            String difficulty,
            String q,
            Pageable pageable
    ) {
        Specification<Question> spec = (root, query, cb) -> {
            if (query != null) {
                query.distinct(true);
            }
            List<Predicate> predicates = new ArrayList<>();

            if (status != null && !status.isBlank()) {
                predicates.add(cb.equal(cb.upper(root.get("status")), status.trim().toUpperCase()));
            }
            if (difficulty != null && !difficulty.isBlank()) {
                predicates.add(cb.equal(cb.upper(root.get("difficulty")), difficulty.trim().toUpperCase()));
            }
            if (positionId != null) {
                Join<Question, Position> posJoin = root.join("positions", JoinType.INNER);
                predicates.add(cb.equal(posJoin.get("id"), positionId));
            }
            if (topicId != null) {
                Join<Question, Topic> topicJoin = root.join("topics", JoinType.INNER);
                predicates.add(cb.equal(topicJoin.get("id"), topicId));
            }
            if (q != null && !q.isBlank()) {
                String pattern = "%" + q.trim().toLowerCase() + "%";
                predicates.add(cb.or(
                        cb.like(cb.lower(root.get("questionText")), pattern),
                        cb.like(cb.lower(root.get("questionCode")), pattern)
                ));
            }
            return cb.and(predicates.toArray(new Predicate[0]));
        };

        Page<QuestionResponse> page = questionRepository.findAll(spec, pageable)
                .map(questionMapper::toResponse);
        return PageResponse.from(page);
    }

    @Transactional(readOnly = true)
    public QuestionResponse getQuestion(Long id) {
        Question question = questionRepository.findById(id)
                .orElseThrow(() -> new AppException(ErrorCode.RESOURCE_NOT_FOUND, "Question not found: " + id));
        return questionMapper.toResponse(question);
    }

    @Transactional
    public MutationResult createQuestion(AdminQuestionRequest req) {
        Long adminId = SecurityUtils.currentUserId();

        String questionCode = (req.questionCode() != null && !req.questionCode().isBlank())
                ? req.questionCode().trim().toUpperCase()
                : generateManualQuestionCode();

        if (questionRepository.existsByQuestionCode(questionCode)) {
            throw new AppException(ErrorCode.DUPLICATE_RESOURCE, "Question code already exists: " + questionCode);
        }

        Question question = new Question();
        question.setQuestionCode(questionCode);
        applyFields(question, req);

        String targetStatus = (req.status() != null && !req.status().isBlank())
                ? req.status().trim().toUpperCase()
                : "APPROVED";
        question.setStatus(targetStatus);
        question.setSourceType(req.sourceType() != null && !req.sourceType().isBlank()
                ? req.sourceType().trim().toUpperCase()
                : "MANUAL");
        if ("APPROVED".equals(targetStatus)) {
            question.setApprovedBy(adminId);
            question.setReviewedAt(LocalDateTime.now());
        }

        Question saved = questionRepository.save(question);
        return new MutationResult(
                questionMapper.toResponse(saved),
                null,
                toSyncPayload(saved)
        );
    }

    @Transactional
    public MutationResult updateQuestion(Long id, AdminQuestionRequest req) {
        Question question = questionRepository.findById(id)
                .orElseThrow(() -> new AppException(ErrorCode.RESOURCE_NOT_FOUND, "Question not found: " + id));

        String previousStatus = question.getStatus();

        if (req.questionCode() != null && !req.questionCode().isBlank()) {
            String newCode = req.questionCode().trim().toUpperCase();
            if (!newCode.equals(question.getQuestionCode()) && questionRepository.existsByQuestionCode(newCode)) {
                throw new AppException(ErrorCode.DUPLICATE_RESOURCE, "Question code already exists: " + newCode);
            }
            question.setQuestionCode(newCode);
        }

        applyFields(question, req);

        if (req.sourceType() != null && !req.sourceType().isBlank()) {
            question.setSourceType(req.sourceType().trim().toUpperCase());
        }
        if (req.status() != null && !req.status().isBlank()) {
            String newStatus = req.status().trim().toUpperCase();
            question.setStatus(newStatus);
            if ("APPROVED".equals(newStatus) && !"APPROVED".equals(previousStatus)) {
                question.setApprovedBy(SecurityUtils.currentUserId());
                question.setReviewedAt(LocalDateTime.now());
            }
        }

        Question saved = questionRepository.save(question);
        return new MutationResult(
                questionMapper.toResponse(saved),
                previousStatus,
                toSyncPayload(saved)
        );
    }

    @Transactional
    public String deleteQuestion(Long id) {
        Question question = questionRepository.findById(id)
                .orElseThrow(() -> new AppException(ErrorCode.RESOURCE_NOT_FOUND, "Question not found: " + id));
        String code = question.getQuestionCode();
        questionRepository.delete(question);
        return code;
    }

    private void applyFields(Question question, AdminQuestionRequest req) {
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
        question.setSourceLicense(trimToNull(req.sourceLicense()));
        if (req.qualityScore() != null) {
            question.setQualityScore(req.qualityScore());
        } else if (question.getQualityScore() == null) {
            question.setQualityScore(BigDecimal.ZERO);
        }
        if (req.suggestedMetadata() != null) {
            question.setSuggestedMetadata(jsonHelper.toJson(req.suggestedMetadata()));
        }
        if (req.confirmedMetadata() != null) {
            question.setConfirmedMetadata(jsonHelper.toJson(req.confirmedMetadata()));
        }
        if (req.positionIds() != null) {
            question.setPositions(resolvePositions(req.positionIds()));
        }
        if (req.topicIds() != null) {
            question.setTopics(resolveTopics(req.topicIds()));
        }
    }

    private Set<Position> resolvePositions(List<Long> positionIds) {
        if (positionIds.isEmpty()) {
            return new LinkedHashSet<>();
        }
        List<Position> found = positionRepository.findAllById(positionIds);
        if (found.size() != new LinkedHashSet<>(positionIds).size()) {
            throw new AppException(ErrorCode.RESOURCE_NOT_FOUND, "One or more positionIds were not found");
        }
        return new LinkedHashSet<>(found);
    }

    private Set<Topic> resolveTopics(List<Long> topicIds) {
        if (topicIds.isEmpty()) {
            return new LinkedHashSet<>();
        }
        List<Topic> found = topicRepository.findAllById(topicIds);
        if (found.size() != new LinkedHashSet<>(topicIds).size()) {
            throw new AppException(ErrorCode.RESOURCE_NOT_FOUND, "One or more topicIds were not found");
        }
        return new LinkedHashSet<>(found);
    }

    private QuestionEmbeddingSyncService.SyncPayload toSyncPayload(Question q) {
        List<String> positionCodes = q.getPositions().stream()
                .map(Position::getPositionCode)
                .toList();
        List<String> topicCodes = q.getTopics().stream()
                .map(Topic::getTopicCode)
                .toList();
        return new QuestionEmbeddingSyncService.SyncPayload(
                q.getQuestionCode(),
                q.getQuestionText(),
                topicCodes,
                positionCodes,
                q.getStatus()
        );
    }

    private String generateManualQuestionCode() {
        for (int i = 0; i < 5; i++) {
            String candidate = "QB_" + UUID.randomUUID().toString().replace("-", "").substring(0, 8).toUpperCase();
            if (!questionRepository.existsByQuestionCode(candidate)) {
                return candidate;
            }
        }
        return "QB_" + UUID.randomUUID().toString().replace("-", "").substring(0, 12).toUpperCase();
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
