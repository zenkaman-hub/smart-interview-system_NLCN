package com.interviewsystem.backend.question.service;

import com.interviewsystem.backend.common.dto.PageResponse;
import com.interviewsystem.backend.common.security.SecurityUtils;
import com.interviewsystem.backend.question.dto.ModerationLogResponse;
import com.interviewsystem.backend.question.dto.QuestionResponse;
import com.interviewsystem.backend.question.dto.ReviewDecisionRequest;
import lombok.RequiredArgsConstructor;
import org.springframework.data.domain.Pageable;
import org.springframework.stereotype.Service;

import java.util.List;

/**
 * Orchestrates community question moderation decisions (DEC-005).
 * Runs FastAPI embedding index sync strictly OUTSIDE the database transaction.
 */
@Service
@RequiredArgsConstructor
public class QuestionModerationService {

    private final QuestionModerationTxService txService;
    private final QuestionEmbeddingSyncService embeddingSyncService;

    public PageResponse<QuestionResponse> getReviewQueue(Pageable pageable) {
        return txService.getReviewQueue(pageable);
    }

    public List<ModerationLogResponse> getModerationLogs(Long questionId) {
        return txService.getModerationLogs(questionId);
    }

    public QuestionResponse decide(Long questionId, ReviewDecisionRequest request) {
        Long currentAdminId = SecurityUtils.currentUserId();
        return decide(questionId, currentAdminId, request);
    }

    public QuestionResponse decide(Long questionId, Long currentAdminId, ReviewDecisionRequest request) {
        QuestionModerationTxService.DecisionResult result =
                txService.applyDecision(questionId, currentAdminId, request);

        if ("APPROVED".equals(result.newStatus())) {
            embeddingSyncService.syncUpsertBestEffort(result.syncPayload());
        } else if ("APPROVED".equals(result.previousStatus())) {
            embeddingSyncService.syncRemoveBestEffort(result.syncPayload().questionCode());
        }

        return result.response();
    }
}
