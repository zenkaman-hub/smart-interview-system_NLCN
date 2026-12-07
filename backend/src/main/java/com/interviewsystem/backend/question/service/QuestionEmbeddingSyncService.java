package com.interviewsystem.backend.question.service;

import com.interviewsystem.backend.aiintegration.FastApiClient;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Synchronizes approved/removed questions with the FastAPI vector embedding index.
 * Intentionally NOT transactional: external HTTP calls must never hold a database connection.
 */
@Slf4j
@Service
@RequiredArgsConstructor
public class QuestionEmbeddingSyncService {

    private final FastApiClient fastApiClient;

    public record SyncPayload(
            String questionCode,
            String questionText,
            List<String> topicCodes,
            List<String> positionCodes,
            String status
    ) {
    }

    public void syncUpsertBestEffort(SyncPayload payload) {
        if (payload == null || payload.questionCode() == null || payload.questionCode().isBlank()) {
            return;
        }
        try {
            Map<String, Object> record = new LinkedHashMap<>();
            record.put("question_id", payload.questionCode());
            record.put("question_text", payload.questionText());
            record.put("topic_ids", payload.topicCodes() != null ? payload.topicCodes() : List.of());
            record.put("position_ids", payload.positionCodes() != null ? payload.positionCodes() : List.of());
            record.put("review_status", payload.status());

            Map<String, Object> request = new LinkedHashMap<>();
            request.put("records", List.of(record));
            request.put("remove_ids", List.of());
            request.put("approved_only", true);

            fastApiClient.syncEmbeddingIndex(request);
            log.info("Synced question [{}] (status={}) to AI embedding index", payload.questionCode(), payload.status());
        } catch (Exception ex) {
            log.warn("Best-effort embedding index sync failed for question [{}]: {}",
                    payload.questionCode(), ex.getMessage());
        }
    }

    public void syncRemoveBestEffort(String questionCode) {
        if (questionCode == null || questionCode.isBlank()) {
            return;
        }
        try {
            Map<String, Object> request = new LinkedHashMap<>();
            request.put("records", List.of());
            request.put("remove_ids", List.of(questionCode));
            request.put("approved_only", true);

            fastApiClient.syncEmbeddingIndex(request);
            log.info("Removed question [{}] from AI embedding index", questionCode);
        } catch (Exception ex) {
            log.warn("Best-effort embedding index removal failed for question [{}]: {}",
                    questionCode, ex.getMessage());
        }
    }
}
