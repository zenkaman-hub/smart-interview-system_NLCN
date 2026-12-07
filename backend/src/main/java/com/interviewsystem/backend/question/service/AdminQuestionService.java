package com.interviewsystem.backend.question.service;

import com.interviewsystem.backend.common.dto.PageResponse;
import com.interviewsystem.backend.question.dto.AdminQuestionRequest;
import com.interviewsystem.backend.question.dto.QuestionResponse;
import lombok.RequiredArgsConstructor;
import org.springframework.data.domain.Pageable;
import org.springframework.stereotype.Service;

/**
 * Orchestrates admin Question CRUD and runs FastAPI embedding sync OUTSIDE database transactions.
 */
@Service
@RequiredArgsConstructor
public class AdminQuestionService {

    private final AdminQuestionTxService txService;
    private final QuestionEmbeddingSyncService embeddingSyncService;

    public PageResponse<QuestionResponse> listQuestions(
            String status,
            Long positionId,
            Long topicId,
            String difficulty,
            String q,
            Pageable pageable
    ) {
        return txService.listQuestions(status, positionId, topicId, difficulty, q, pageable);
    }

    public QuestionResponse getQuestion(Long id) {
        return txService.getQuestion(id);
    }

    public QuestionResponse createQuestion(AdminQuestionRequest req) {
        AdminQuestionTxService.MutationResult result = txService.createQuestion(req);
        if ("APPROVED".equals(result.syncPayload().status())) {
            embeddingSyncService.syncUpsertBestEffort(result.syncPayload());
        }
        return result.response();
    }

    public QuestionResponse updateQuestion(Long id, AdminQuestionRequest req) {
        AdminQuestionTxService.MutationResult result = txService.updateQuestion(id, req);
        String newStatus = result.syncPayload().status();
        if ("APPROVED".equals(newStatus)) {
            embeddingSyncService.syncUpsertBestEffort(result.syncPayload());
        } else if ("APPROVED".equals(result.previousStatus())) {
            embeddingSyncService.syncRemoveBestEffort(result.syncPayload().questionCode());
        }
        return result.response();
    }

    public void deleteQuestion(Long id) {
        String deletedCode = txService.deleteQuestion(id);
        embeddingSyncService.syncRemoveBestEffort(deletedCode);
    }
}
