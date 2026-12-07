package com.interviewsystem.backend.question.service;

import com.interviewsystem.backend.catalog.entity.Position;
import com.interviewsystem.backend.catalog.entity.Topic;
import com.interviewsystem.backend.common.dto.PageResponse;
import com.interviewsystem.backend.common.exception.AppException;
import com.interviewsystem.backend.common.exception.ErrorCode;
import com.interviewsystem.backend.question.dto.ModerationLogResponse;
import com.interviewsystem.backend.question.dto.QuestionResponse;
import com.interviewsystem.backend.question.dto.ReviewDecisionRequest;
import com.interviewsystem.backend.question.entity.Question;
import com.interviewsystem.backend.question.entity.QuestionModerationLog;
import com.interviewsystem.backend.question.repository.QuestionModerationLogRepository;
import com.interviewsystem.backend.question.repository.QuestionRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.util.List;

@Service
@RequiredArgsConstructor
public class QuestionModerationTxService {

    private final QuestionRepository questionRepository;
    private final QuestionModerationLogRepository moderationLogRepository;
    private final QuestionMapper questionMapper;

    public record DecisionResult(
            QuestionResponse response,
            String previousStatus,
            String newStatus,
            QuestionEmbeddingSyncService.SyncPayload syncPayload
    ) {
    }

    @Transactional(readOnly = true)
    public PageResponse<QuestionResponse> getReviewQueue(Pageable pageable) {
        Page<QuestionResponse> page = questionRepository
                .findByStatusOrderByCreatedAtAsc("PENDING_REVIEW", pageable)
                .map(questionMapper::toResponse);
        return PageResponse.from(page);
    }

    @Transactional(readOnly = true)
    public List<ModerationLogResponse> getModerationLogs(Long questionId) {
        if (!questionRepository.existsById(questionId)) {
            throw new AppException(ErrorCode.RESOURCE_NOT_FOUND, "Question not found: " + questionId);
        }
        return moderationLogRepository.findByQuestionIdOrderByCreatedAtDesc(questionId)
                .stream()
                .map(questionMapper::toLogResponse)
                .toList();
    }

    @Transactional
    public DecisionResult applyDecision(Long questionId, Long currentAdminId, ReviewDecisionRequest req) {
        Question question = questionRepository.findById(questionId)
                .orElseThrow(() -> new AppException(ErrorCode.RESOURCE_NOT_FOUND, "Question not found: " + questionId));

        // CRITICAL DEC-005 RULE: Contributors cannot approve/review their own questions
        if (question.getContributorId() != null && question.getContributorId().equals(currentAdminId)) {
            throw new AppException(ErrorCode.SELF_APPROVAL_NOT_ALLOWED);
        }

        if (req == null || req.decision() == null || req.decision().isBlank()) {
            throw new AppException(ErrorCode.VALIDATION_ERROR, "Review decision is required");
        }

        String decision = req.decision().trim().toUpperCase();
        String newStatus = switch (decision) {
            case "APPROVED" -> "APPROVED";
            case "REJECTED" -> "REJECTED";
            case "CHANGES_REQUESTED" -> "DRAFT";
            default -> throw new AppException(
                    ErrorCode.VALIDATION_ERROR,
                    "Invalid decision. Must be APPROVED, REJECTED, or CHANGES_REQUESTED"
            );
        };

        String notes = req.notes() != null ? req.notes().trim() : null;
        if (("REJECTED".equals(decision) || "CHANGES_REQUESTED".equals(decision))
                && (notes == null || notes.isBlank())) {
            throw new AppException(
                    ErrorCode.VALIDATION_ERROR,
                    "Review notes are required when rejecting or requesting changes"
            );
        }

        String previousStatus = question.getStatus();
        question.setStatus(newStatus);
        question.setApprovedBy(currentAdminId);
        question.setReviewNotes(notes != null && !notes.isEmpty() ? notes : null);
        question.setReviewedAt(LocalDateTime.now());

        Question saved = questionRepository.save(question);

        QuestionModerationLog log = new QuestionModerationLog();
        log.setQuestion(saved);
        log.setReviewerId(currentAdminId);
        log.setAction(decision);
        log.setPreviousStatus(previousStatus);
        log.setNewStatus(newStatus);
        log.setNotes(notes != null && !notes.isEmpty() ? notes : null);
        moderationLogRepository.save(log);

        List<String> positionCodes = saved.getPositions().stream()
                .map(Position::getPositionCode)
                .toList();
        List<String> topicCodes = saved.getTopics().stream()
                .map(Topic::getTopicCode)
                .toList();

        QuestionEmbeddingSyncService.SyncPayload syncPayload = new QuestionEmbeddingSyncService.SyncPayload(
                saved.getQuestionCode(),
                saved.getQuestionText(),
                topicCodes,
                positionCodes,
                saved.getStatus()
        );

        return new DecisionResult(
                questionMapper.toResponse(saved),
                previousStatus,
                newStatus,
                syncPayload
        );
    }
}
