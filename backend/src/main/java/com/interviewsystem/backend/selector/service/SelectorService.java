package com.interviewsystem.backend.selector.service;

import com.interviewsystem.backend.aiintegration.FastApiClient;
import com.interviewsystem.backend.catalog.entity.InterviewTopic;
import com.interviewsystem.backend.catalog.entity.Topic;
import com.interviewsystem.backend.common.exception.AppException;
import com.interviewsystem.backend.common.exception.ErrorCode;
import com.interviewsystem.backend.cv.entity.Cv;
import com.interviewsystem.backend.interview.dto.CreateSessionRequest;
import com.interviewsystem.backend.question.entity.Question;
import com.interviewsystem.backend.selector.dto.SelectedCandidate;
import com.interviewsystem.backend.selector.dto.SelectionResult;
import com.interviewsystem.backend.selector.dto.SelectorCandidateRecord;
import com.interviewsystem.backend.selector.dto.SelectorContext;
import com.interviewsystem.backend.selector.dto.TopicAllocation;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import tools.jackson.core.JacksonException;
import tools.jackson.core.type.TypeReference;
import tools.jackson.databind.ObjectMapper;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;

@Slf4j
@Service
@RequiredArgsConstructor
public class SelectorService {

    private static final Set<String> VALID_LEVELS = Set.of("INTERN", "FRESHER", "JUNIOR", "MIDDLE", "SENIOR");
    private static final Set<String> VALID_DIFFICULTIES = Set.of("EASY", "MEDIUM", "HARD");
    private static final Set<String> VALID_QUESTION_TYPES = Set.of(
            "TECHNICAL", "BEHAVIORAL", "EXPERIENCE", "SCENARIO", "PROBLEM_SOLVING", "SYSTEM_DESIGN", "DEEP_DIVE"
    );
    private static final Map<String, Integer> DIFFICULTY_RANK = Map.of(
            "EASY", 1,
            "MEDIUM", 2,
            "HARD", 3
    );
    private static final TypeReference<Map<String, Object>> MAP_TYPE = new TypeReference<>() {};
    private static final TypeReference<List<String>> STRING_LIST_TYPE = new TypeReference<>() {};

    private final SelectorDataLoader selectorDataLoader;
    private final FastApiClient fastApiClient;
    private final ObjectMapper objectMapper;

    /**
     * Selects APPROVED questions for a STANDARD interview session.
     * Deliberately NOT annotated with @Transactional so FastAPI HTTP calls never hold a DB connection.
     */
    public SelectionResult selectForStandardSession(Long userId, CreateSessionRequest request) {
        SelectorContext context = selectorDataLoader.loadContext(userId, request);

        if (context.approvedCandidates().isEmpty()) {
            throw new AppException(
                    ErrorCode.BUSINESS_RULE_VIOLATION,
                    "No APPROVED questions are available in the question bank"
            );
        }

        int totalQuestions = request.totalQuestions() != null ? request.totalQuestions() : 5;
        String targetLevel = normalizeLevel(request.level());
        String difficulty = normalizeDifficulty(request.difficulty());
        boolean autoTopicDistribution = request.autoTopicDistribution() == null || request.autoTopicDistribution();

        // 1. Best-effort CV personalization outside @Transactional
        Map<String, Object> cvPersonalization = fetchCvPersonalizationBestEffort(
                context.cv(),
                context.position().getPositionCode(),
                targetLevel,
                request.jdText()
        );

        // 2. Build topic distribution
        Map<String, Double> topicDistribution = resolveTopicDistribution(
                context,
                autoTopicDistribution,
                cvPersonalization
        );

        // 3. Call FastAPI Question Selector outside @Transactional
        Map<String, SelectorCandidateRecord> candidateByCode = new LinkedHashMap<>();
        for (SelectorCandidateRecord rec : context.approvedCandidates()) {
            if (rec.question().getQuestionCode() != null) {
                candidateByCode.put(rec.question().getQuestionCode(), rec);
            }
        }

        try {
            Map<String, Object> payload = buildScoreCandidatesPayload(
                    context,
                    targetLevel,
                    difficulty,
                    totalQuestions,
                    topicDistribution,
                    cvPersonalization
            );
            Map<String, Object> envelope = fastApiClient.scoreCandidates(payload);
            Map<String, Object> data = fastApiClient.extractData(envelope);
            SelectionResult aiResult = parseAiSelectionResult(data, context, candidateByCode, totalQuestions);
            if (aiResult != null && !aiResult.selectedCandidates().isEmpty()) {
                return aiResult;
            }
            log.warn("AI selector returned empty selected_questions; falling back to local selection");
        } catch (Exception ex) {
            log.warn("FastAPI score-candidates unavailable ({}); falling back to deterministic local selection", ex.getMessage());
        }

        // 4. Deterministic local fallback
        return selectLocallyFallback(context, difficulty, totalQuestions);
    }

    private Map<String, Object> fetchCvPersonalizationBestEffort(
            Cv cv,
            String positionCode,
            String targetLevel,
            String jdText
    ) {
        if (cv == null || cv.getParsedProfile() == null || cv.getParsedProfile().isBlank()) {
            return null;
        }
        try {
            Map<String, Object> profileMap = objectMapper.readValue(cv.getParsedProfile(), MAP_TYPE);
            if (profileMap == null || profileMap.isEmpty()) {
                return null;
            }
            Map<String, Object> payload = new LinkedHashMap<>();
            if (profileMap.containsKey("parsed_cv")) {
                payload.put("parsed_cv", profileMap.get("parsed_cv"));
                if (profileMap.get("normalized_skills") != null) {
                    payload.put("normalized_skills", profileMap.get("normalized_skills"));
                }
            } else {
                payload.put("parsed_cv", profileMap);
            }
            payload.put("position_id", positionCode);
            payload.put("target_level", targetLevel);
            if (jdText != null && !jdText.isBlank()) {
                payload.put("jd_text", jdText.trim());
            }

            Map<String, Object> envelope = fastApiClient.generateCvPersonalization(payload);
            return fastApiClient.extractData(envelope);
        } catch (Exception ex) {
            log.warn("CV personalization failed for cvId={} ({}); continuing without CV personalization",
                    cv.getId(), ex.getMessage());
            return null;
        }
    }

    @SuppressWarnings("unchecked")
    private Map<String, Double> resolveTopicDistribution(
            SelectorContext context,
            boolean autoTopicDistribution,
            Map<String, Object> cvPersonalization
    ) {
        Map<String, Double> dist = new LinkedHashMap<>();

        if (!context.requestedTopics().isEmpty()) {
            double equalWeight = 1.0 / context.requestedTopics().size();
            for (Topic t : context.requestedTopics()) {
                if (t.getTopicCode() != null && !t.getTopicCode().isBlank()) {
                    dist.put(t.getTopicCode(), equalWeight);
                }
            }
            return dist;
        }

        if (autoTopicDistribution && cvPersonalization != null) {
            Object suggested = cvPersonalization.get("suggested_topic_distribution");
            if (suggested instanceof Map<?, ?> rawMap && !rawMap.isEmpty()) {
                for (Map.Entry<?, ?> entry : rawMap.entrySet()) {
                    if (entry.getKey() instanceof String key && !key.isBlank() && entry.getValue() instanceof Number num) {
                        double val = num.doubleValue();
                        if (val > 0.0) {
                            dist.put(key.trim(), val);
                        }
                    }
                }
                if (!dist.isEmpty()) {
                    return dist;
                }
            }
        }

        if (!context.positionTopics().isEmpty()) {
            double totalWeight = 0.0;
            for (InterviewTopic it : context.positionTopics()) {
                if (Boolean.TRUE.equals(it.getIsActive()) && it.getTopic() != null && it.getWeight() != null) {
                    totalWeight += it.getWeight().doubleValue();
                }
            }
            if (totalWeight > 0.0) {
                for (InterviewTopic it : context.positionTopics()) {
                    if (Boolean.TRUE.equals(it.getIsActive()) && it.getTopic() != null && it.getWeight() != null) {
                        double w = it.getWeight().doubleValue() / totalWeight;
                        if (w > 0.0) {
                            dist.put(it.getTopic().getTopicCode(), w);
                        }
                    }
                }
            }
        }

        return dist;
    }

    private Map<String, Object> buildScoreCandidatesPayload(
            SelectorContext context,
            String targetLevel,
            String difficulty,
            int totalQuestions,
            Map<String, Double> topicDistribution,
            Map<String, Object> cvPersonalization
    ) {
        Map<String, Object> payload = new LinkedHashMap<>();
        payload.put("position_id", context.position().getPositionCode());

        List<String> requestedTopicCodes = context.requestedTopics().stream()
                .map(Topic::getTopicCode)
                .filter(code -> code != null && !code.isBlank())
                .toList();
        payload.put("topic_ids", requestedTopicCodes);
        payload.put("topic_distribution", topicDistribution);
        payload.put("target_level", targetLevel);

        List<String> allowedDifficulties = VALID_DIFFICULTIES.contains(difficulty)
                ? List.of(difficulty)
                : List.of();
        payload.put("allowed_difficulties", allowedDifficulties);

        String typeCode = context.interviewType().getTypeCode() != null
                ? context.interviewType().getTypeCode().trim().toUpperCase(Locale.ROOT)
                : "";
        List<String> allowedTypes = VALID_QUESTION_TYPES.contains(typeCode)
                ? List.of(typeCode)
                : List.of();
        payload.put("allowed_question_types", allowedTypes);

        payload.put("target_count", totalQuestions);

        if (cvPersonalization != null) {
            if (cvPersonalization.get("cv_summary") instanceof String summary && !summary.isBlank()) {
                payload.put("cv_summary", summary);
            }
            payload.put("cv_skills", toStringList(cvPersonalization.get("cv_skills")));
            payload.put("focus_keywords", toStringList(cvPersonalization.get("focus_keywords")));
        }

        List<Map<String, Object>> candidateMaps = new ArrayList<>(context.approvedCandidates().size());
        for (SelectorCandidateRecord rec : context.approvedCandidates()) {
            Question q = rec.question();
            Map<String, Object> item = new LinkedHashMap<>();
            item.put("question_id", q.getQuestionCode());
            item.put("question_text", q.getQuestionText());
            item.put("field_ids", rec.fieldCodes());
            item.put("position_ids", rec.positionCodes());
            item.put("topic_ids", rec.topicCodes());
            item.put("question_type", normalizeQuestionType(q.getQuestionType()));
            item.put("difficulty", normalizeCandidateDifficulty(q.getDifficulty()));
            item.put("applicable_levels", parseJsonStringList(q.getApplicableLevels()));
            if (q.getCognitiveLevel() != null && !q.getCognitiveLevel().isBlank()) {
                item.put("cognitive_level", q.getCognitiveLevel());
            }
            item.put("core_concepts", parseJsonStringList(q.getCoreConcepts()));
            item.put("expected_keywords", parseJsonStringList(q.getExpectedKeywords()));
            item.put("review_status", "APPROVED");
            candidateMaps.add(item);
        }
        payload.put("candidates", candidateMaps);

        List<Map<String, Object>> historyMaps = new ArrayList<>();
        for (String code : context.previouslyAskedCodes()) {
            historyMaps.add(Map.of("question_id", code));
        }
        payload.put("history", historyMaps);

        payload.put("strategy", topicDistribution.isEmpty() ? "BALANCED" : "TOPIC_RATIO");
        payload.put("sort_order", "DIFFICULTY_ASC");
        return payload;
    }

    @SuppressWarnings("unchecked")
    private SelectionResult parseAiSelectionResult(
            Map<String, Object> data,
            SelectorContext context,
            Map<String, SelectorCandidateRecord> candidateByCode,
            int totalQuestions
    ) {
        if (data == null) {
            return null;
        }
        Object rawSelected = data.get("selected_questions");
        if (!(rawSelected instanceof List<?> selectedList) || selectedList.isEmpty()) {
            return null;
        }

        List<SelectedCandidate> selected = new ArrayList<>();
        Set<String> seenCodes = new HashSet<>();

        for (Object obj : selectedList) {
            if (!(obj instanceof Map<?, ?> item)) {
                continue;
            }
            Object qidObj = item.get("question_id");
            if (!(qidObj instanceof String qCode) || !candidateByCode.containsKey(qCode) || !seenCodes.add(qCode)) {
                continue;
            }
            SelectorCandidateRecord rec = candidateByCode.get(qCode);
            Map<?, ?> components = item.get("score_components") instanceof Map<?, ?> m ? m : Map.of();

            String primaryTopicCode = rec.topicCodes().isEmpty() ? null : rec.topicCodes().get(0);
            String primaryTopicName = rec.topicNames().isEmpty() ? null : rec.topicNames().get(0);
            if (item.get("topic_ids") instanceof List<?> tList && !tList.isEmpty() && tList.get(0) instanceof String tc) {
                primaryTopicCode = tc;
                Topic topic = context.topicByCode().get(tc);
                if (topic != null) {
                    primaryTopicName = topic.getTopicName();
                }
            }

            selected.add(new SelectedCandidate(
                    rec,
                    primaryTopicName,
                    primaryTopicCode,
                    toScaledScore(components.get("relevance")),
                    toScaledScore(components.get("difficulty_fit")),
                    toScaledScore(components.get("novelty")),
                    toScaledScore(components.get("diversity")),
                    toScaledScore(item.get("final_score")),
                    item.get("selection_reason") instanceof String r ? r : "Selected by AI Question Selector"
            ));
            if (selected.size() >= totalQuestions) {
                break;
            }
        }

        if (selected.isEmpty()) {
            return null;
        }

        List<TopicAllocation> allocations = parseTopicAllocations(data.get("topic_coverage"), context, selected);
        return new SelectionResult(
                context.position(),
                context.interviewType(),
                selected,
                allocations,
                false
        );
    }

    private List<TopicAllocation> parseTopicAllocations(
            Object rawCoverage,
            SelectorContext context,
            List<SelectedCandidate> selected
    ) {
        Map<Long, TopicAllocation> byTopicId = new LinkedHashMap<>();
        if (rawCoverage instanceof List<?> list) {
            for (Object obj : list) {
                if (!(obj instanceof Map<?, ?> item)) {
                    continue;
                }
                if (!(item.get("topic_id") instanceof String topicCode)) {
                    continue;
                }
                Topic topic = context.topicByCode().get(topicCode);
                if (topic == null || topic.getId() == null) {
                    continue;
                }
                int selectedCount = item.get("selected_count") instanceof Number n ? n.intValue() : 0;
                int targetCount = item.get("target_count") instanceof Number n ? n.intValue() : selectedCount;
                byTopicId.put(topic.getId(), new TopicAllocation(
                        topic.getId(),
                        topicCode,
                        targetCount,
                        selectedCount,
                        "Allocated by AI Question Selector"
                ));
            }
        }
        if (byTopicId.isEmpty()) {
            return buildTopicAllocationsFromSelected(selected, context, "Allocated by AI Question Selector");
        }
        return new ArrayList<>(byTopicId.values());
    }

    private SelectionResult selectLocallyFallback(
            SelectorContext context,
            String difficulty,
            int totalQuestions
    ) {
        Long positionId = context.position().getId();
        Set<Long> requestedTopicIds = new LinkedHashSet<>();
        for (Topic t : context.requestedTopics()) {
            if (t.getId() != null) {
                requestedTopicIds.add(t.getId());
            }
        }
        String typeCode = context.interviewType().getTypeCode() != null
                ? context.interviewType().getTypeCode().trim().toUpperCase(Locale.ROOT)
                : "";
        boolean filterByType = VALID_QUESTION_TYPES.contains(typeCode);
        boolean filterByDifficulty = VALID_DIFFICULTIES.contains(difficulty);
        Set<String> previouslyAsked = new HashSet<>(context.previouslyAskedCodes());

        // Tiered matching: prefer exact match (position + topic + difficulty + type + unseen),
        // then relax constraints progressively so we always return up to totalQuestions APPROVED questions.
        List<SelectorCandidateRecord> ranked = new ArrayList<>(context.approvedCandidates());
        ranked.sort(Comparator
                .comparingInt((SelectorCandidateRecord r) -> computeFallbackMatchScore(
                        r, positionId, requestedTopicIds, difficulty, filterByDifficulty, typeCode, filterByType, previouslyAsked
                ))
                .reversed()
                .thenComparingInt(r -> DIFFICULTY_RANK.getOrDefault(normalizeCandidateDifficulty(r.question().getDifficulty()), 2))
                .thenComparing(r -> r.question().getQuestionCode() != null ? r.question().getQuestionCode() : "")
        );

        int limit = Math.min(totalQuestions, ranked.size());
        List<SelectorCandidateRecord> picked = new ArrayList<>(ranked.subList(0, limit));

        // Sort final set EASY -> MEDIUM -> HARD
        picked.sort(Comparator
                .comparingInt((SelectorCandidateRecord r) ->
                        DIFFICULTY_RANK.getOrDefault(normalizeCandidateDifficulty(r.question().getDifficulty()), 2))
                .thenComparing(r -> r.question().getQuestionCode() != null ? r.question().getQuestionCode() : "")
        );

        List<SelectedCandidate> selected = new ArrayList<>(picked.size());
        for (SelectorCandidateRecord rec : picked) {
            String primaryTopicName = rec.topicNames().isEmpty() ? null : rec.topicNames().get(0);
            String primaryTopicCode = rec.topicCodes().isEmpty() ? null : rec.topicCodes().get(0);
            selected.add(new SelectedCandidate(
                    rec,
                    primaryTopicName,
                    primaryTopicCode,
                    BigDecimal.valueOf(75.00).setScale(2, RoundingMode.HALF_UP),
                    BigDecimal.valueOf(75.00).setScale(2, RoundingMode.HALF_UP),
                    previouslyAsked.contains(rec.question().getQuestionCode())
                            ? BigDecimal.valueOf(40.00).setScale(2, RoundingMode.HALF_UP)
                            : BigDecimal.valueOf(100.00).setScale(2, RoundingMode.HALF_UP),
                    BigDecimal.valueOf(80.00).setScale(2, RoundingMode.HALF_UP),
                    BigDecimal.valueOf(78.00).setScale(2, RoundingMode.HALF_UP),
                    "Selected via deterministic local fallback"
            ));
        }

        List<TopicAllocation> allocations = buildTopicAllocationsFromSelected(
                selected,
                context,
                "Allocated via deterministic local fallback"
        );

        return new SelectionResult(
                context.position(),
                context.interviewType(),
                selected,
                allocations,
                true
        );
    }

    private int computeFallbackMatchScore(
            SelectorCandidateRecord rec,
            Long positionId,
            Set<Long> requestedTopicIds,
            String difficulty,
            boolean filterByDifficulty,
            String typeCode,
            boolean filterByType,
            Set<String> previouslyAsked
    ) {
        int score = 0;
        if (rec.positionIds().contains(positionId)) {
            score += 40;
        }
        if (!requestedTopicIds.isEmpty()) {
            boolean topicMatches = rec.topicIds().stream().anyMatch(requestedTopicIds::contains);
            if (topicMatches) {
                score += 30;
            }
        }
        if (filterByDifficulty && difficulty.equalsIgnoreCase(rec.question().getDifficulty())) {
            score += 15;
        }
        if (filterByType && typeCode.equalsIgnoreCase(rec.question().getQuestionType())) {
            score += 10;
        }
        if (!previouslyAsked.contains(rec.question().getQuestionCode())) {
            score += 20;
        }
        return score;
    }

    private List<TopicAllocation> buildTopicAllocationsFromSelected(
            List<SelectedCandidate> selected,
            SelectorContext context,
            String reason
    ) {
        Map<Long, Integer> countsByTopicId = new LinkedHashMap<>();
        Map<Long, String> codeByTopicId = new HashMap<>();
        for (SelectedCandidate item : selected) {
            String tc = item.primaryTopicCode();
            if (tc == null) {
                continue;
            }
            Topic topic = context.topicByCode().get(tc);
            if (topic == null || topic.getId() == null) {
                continue;
            }
            countsByTopicId.merge(topic.getId(), 1, Integer::sum);
            codeByTopicId.put(topic.getId(), tc);
        }

        List<TopicAllocation> result = new ArrayList<>();
        for (Map.Entry<Long, Integer> entry : countsByTopicId.entrySet()) {
            result.add(new TopicAllocation(
                    entry.getKey(),
                    codeByTopicId.get(entry.getKey()),
                    entry.getValue(),
                    entry.getValue(),
                    reason
            ));
        }
        return result;
    }

    private BigDecimal toScaledScore(Object raw) {
        if (!(raw instanceof Number num)) {
            return null;
        }
        double val = num.doubleValue();
        if (val <= 1.0) {
            val = val * 100.0;
        }
        val = Math.max(0.0, Math.min(100.0, val));
        return BigDecimal.valueOf(val).setScale(2, RoundingMode.HALF_UP);
    }

    private String normalizeLevel(String level) {
        if (level == null || level.isBlank()) {
            return "JUNIOR";
        }
        String upper = level.trim().toUpperCase(Locale.ROOT);
        return VALID_LEVELS.contains(upper) ? upper : "JUNIOR";
    }

    private String normalizeDifficulty(String difficulty) {
        if (difficulty == null || difficulty.isBlank()) {
            return "MEDIUM";
        }
        return difficulty.trim().toUpperCase(Locale.ROOT);
    }

    private String normalizeCandidateDifficulty(String difficulty) {
        if (difficulty == null || difficulty.isBlank()) {
            return "MEDIUM";
        }
        String upper = difficulty.trim().toUpperCase(Locale.ROOT);
        return VALID_DIFFICULTIES.contains(upper) ? upper : "MEDIUM";
    }

    private String normalizeQuestionType(String type) {
        if (type == null || type.isBlank()) {
            return "TECHNICAL";
        }
        String upper = type.trim().toUpperCase(Locale.ROOT);
        return VALID_QUESTION_TYPES.contains(upper) ? upper : "TECHNICAL";
    }

    private List<String> parseJsonStringList(String json) {
        if (json == null || json.isBlank()) {
            return Collections.emptyList();
        }
        try {
            List<String> list = objectMapper.readValue(json, STRING_LIST_TYPE);
            return list != null ? list : Collections.emptyList();
        } catch (JacksonException ex) {
            return Collections.emptyList();
        }
    }

    private List<String> toStringList(Object raw) {
        if (!(raw instanceof List<?> list)) {
            return List.of();
        }
        List<String> out = new ArrayList<>();
        for (Object item : list) {
            if (item instanceof String s && !s.isBlank()) {
                out.add(s.trim());
            }
        }
        return out;
    }
}
