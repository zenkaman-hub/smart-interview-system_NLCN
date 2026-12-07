package com.interviewsystem.backend.interview.service;

import com.interviewsystem.backend.catalog.entity.InterviewType;
import com.interviewsystem.backend.catalog.entity.Position;
import com.interviewsystem.backend.catalog.repository.InterviewTypeRepository;
import com.interviewsystem.backend.catalog.repository.PositionRepository;
import com.interviewsystem.backend.common.exception.AppException;
import com.interviewsystem.backend.common.exception.ErrorCode;
import com.interviewsystem.backend.common.security.SecurityUtils;
import com.interviewsystem.backend.cv.entity.Cv;
import com.interviewsystem.backend.cv.repository.CvRepository;
import com.interviewsystem.backend.interview.dto.CreateSessionRequest;
import com.interviewsystem.backend.interview.dto.CustomQuestionInput;
import com.interviewsystem.backend.interview.dto.InterviewSessionDetailResponse;
import com.interviewsystem.backend.interview.dto.SessionQuestionItemResponse;
import com.interviewsystem.backend.interview.entity.InterviewConfig;
import com.interviewsystem.backend.interview.entity.InterviewSession;
import com.interviewsystem.backend.interview.entity.SessionQuestion;
import com.interviewsystem.backend.interview.entity.SessionTopicDistribution;
import com.interviewsystem.backend.interview.repository.InterviewConfigRepository;
import com.interviewsystem.backend.interview.repository.InterviewSessionRepository;
import com.interviewsystem.backend.interview.repository.SessionQuestionRepository;
import com.interviewsystem.backend.interview.repository.SessionTopicDistributionRepository;
import com.interviewsystem.backend.question.entity.Question;
import com.interviewsystem.backend.selector.dto.SelectedCandidate;
import com.interviewsystem.backend.selector.dto.SelectionResult;
import com.interviewsystem.backend.selector.dto.TopicAllocation;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import tools.jackson.core.JacksonException;
import tools.jackson.core.type.TypeReference;
import tools.jackson.databind.ObjectMapper;

import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;

@Slf4j
@Service
@RequiredArgsConstructor
public class InterviewSessionTxService {

    private static final TypeReference<Map<String, Object>> MAP_TYPE = new TypeReference<>() {};
    private static final TypeReference<List<String>> STRING_LIST_TYPE = new TypeReference<>() {};

    private final InterviewConfigRepository interviewConfigRepository;
    private final InterviewSessionRepository interviewSessionRepository;
    private final SessionTopicDistributionRepository sessionTopicDistributionRepository;
    private final SessionQuestionRepository sessionQuestionRepository;
    private final PositionRepository positionRepository;
    private final InterviewTypeRepository interviewTypeRepository;
    private final CvRepository cvRepository;
    private final ObjectMapper objectMapper;

    @Transactional
    public InterviewSessionDetailResponse persistStandardSession(
            Long userId,
            CreateSessionRequest request,
            SelectionResult selectionResult
    ) {
        List<SelectedCandidate> selected = selectionResult.selectedCandidates();
        int totalQuestions = selected.size();
        String level = normalizeOrDefault(request.level(), "JUNIOR");
        String difficulty = normalizeOrDefault(request.difficulty(), "MEDIUM");
        int durationMinutes = request.durationMinutes() != null
                ? request.durationMinutes()
                : Math.max(10, totalQuestions * 3);

        InterviewConfig config = new InterviewConfig();
        config.setPositionId(selectionResult.position().getId());
        config.setInterviewTypeId(selectionResult.interviewType().getId());
        config.setLevel(level);
        config.setDifficulty(difficulty);
        config.setTotalQuestions(totalQuestions);
        config.setDurationMinutes(durationMinutes);
        config = interviewConfigRepository.save(config);

        InterviewSession session = new InterviewSession();
        session.setUserId(userId);
        session.setCvId(request.cvId());
        session.setConfigId(config.getId());
        session.setSessionMode("STANDARD");
        session.setTitle(resolveTitle(request.title(), selectionResult.position().getPositionName(), level));
        session.setJdText(trimToNull(request.jdText()));
        session.setStatus("PENDING");
        session = interviewSessionRepository.save(session);

        // Save deduplicated session_topic_distributions
        Set<Long> savedTopicIds = new HashSet<>();
        for (TopicAllocation alloc : selectionResult.topicAllocations()) {
            if (alloc.topicId() == null || !savedTopicIds.add(alloc.topicId())) {
                continue;
            }
            SessionTopicDistribution dist = new SessionTopicDistribution();
            dist.setSessionId(session.getId());
            dist.setTopicId(alloc.topicId());
            dist.setRequestedQuestions(alloc.requestedQuestions());
            dist.setFinalQuestions(alloc.finalQuestions());
            dist.setLlmReason(alloc.reason());
            sessionTopicDistributionRepository.save(dist);
        }

        List<SessionQuestion> savedQuestions = new ArrayList<>(totalQuestions);
        int seq = 1;
        for (SelectedCandidate item : selected) {
            Question q = item.candidate().question();
            SessionQuestion sq = new SessionQuestion();
            sq.setSessionId(session.getId());
            sq.setQuestionId(q.getId());
            sq.setParentSessionQuestionId(null);
            sq.setIsFollowUp(false);
            sq.setIncludeInMainAverage(true);
            sq.setQuestionText(q.getQuestionText());
            sq.setQuestionSnapshot(buildStandardSnapshotJson(q, item.primaryTopicName(), item.primaryTopicCode()));
            sq.setSequenceNumber(seq++);
            sq.setSourceType("QUESTION_BANK");
            sq.setRelevanceScore(item.relevanceScore());
            sq.setDifficultyScore(item.difficultyScore());
            sq.setNoveltyScore(item.noveltyScore());
            sq.setDiversityScore(item.diversityScore());
            sq.setSelectionScore(item.selectionScore());
            sq.setSelectionReason(item.selectionReason());
            savedQuestions.add(sessionQuestionRepository.save(sq));
        }

        return buildDetailResponse(
                session,
                config,
                selectionResult.position().getPositionName(),
                selectionResult.interviewType().getTypeName(),
                savedQuestions
        );
    }

    @Transactional
    public InterviewSessionDetailResponse persistCustomSession(Long userId, CreateSessionRequest request) {
        if (request.cvId() != null) {
            Cv cv = cvRepository.findById(request.cvId())
                    .orElseThrow(() -> new AppException(ErrorCode.RESOURCE_NOT_FOUND, "CV not found"));
            SecurityUtils.assertOwnerOrAdmin(cv.getUserId());
        }

        String positionName = null;
        if (request.positionId() != null) {
            Position position = positionRepository.findById(request.positionId())
                    .orElseThrow(() -> new AppException(ErrorCode.RESOURCE_NOT_FOUND, "Position not found"));
            positionName = position.getPositionName();
        }

        String interviewTypeName = null;
        if (request.interviewTypeId() != null) {
            InterviewType interviewType = interviewTypeRepository.findById(request.interviewTypeId())
                    .orElseThrow(() -> new AppException(ErrorCode.RESOURCE_NOT_FOUND, "Interview type not found"));
            interviewTypeName = interviewType.getTypeName();
        }

        List<CustomQuestionInput> customQuestions = request.customQuestions();
        int totalQuestions = customQuestions.size();
        String level = normalizeOrDefault(request.level(), "JUNIOR");
        String difficulty = normalizeOrDefault(request.difficulty(), "MEDIUM");
        int durationMinutes = request.durationMinutes() != null
                ? request.durationMinutes()
                : Math.max(10, totalQuestions * 3);

        InterviewConfig config = new InterviewConfig();
        config.setPositionId(request.positionId());
        config.setInterviewTypeId(request.interviewTypeId());
        config.setLevel(level);
        config.setDifficulty(difficulty);
        config.setTotalQuestions(totalQuestions);
        config.setDurationMinutes(durationMinutes);
        config = interviewConfigRepository.save(config);

        InterviewSession session = new InterviewSession();
        session.setUserId(userId);
        session.setCvId(request.cvId());
        session.setConfigId(config.getId());
        session.setSessionMode("CUSTOM");
        session.setTitle(resolveCustomTitle(request.title()));
        session.setJdText(trimToNull(request.jdText()));
        session.setStatus("PENDING");
        session = interviewSessionRepository.save(session);

        // DEC-008: CUSTOM questions MUST keep questionId = null and NEVER insert into questions table.
        List<SessionQuestion> savedQuestions = new ArrayList<>(totalQuestions);
        int seq = 1;
        for (CustomQuestionInput item : customQuestions) {
            SessionQuestion sq = new SessionQuestion();
            sq.setSessionId(session.getId());
            sq.setQuestionId(null);
            sq.setParentSessionQuestionId(null);
            sq.setIsFollowUp(false);
            sq.setIncludeInMainAverage(true);
            sq.setQuestionText(item.questionText().trim());
            sq.setQuestionSnapshot(buildCustomSnapshotJson(item, difficulty));
            sq.setSequenceNumber(seq++);
            sq.setSourceType("CUSTOM");
            savedQuestions.add(sessionQuestionRepository.save(sq));
        }

        return buildDetailResponse(session, config, positionName, interviewTypeName, savedQuestions);
    }

    @Transactional(readOnly = true)
    public InterviewSessionDetailResponse getSessionDetail(Long sessionId) {
        InterviewSession session = findSessionOrThrow(sessionId);
        SecurityUtils.assertOwnerOrAdmin(session.getUserId());
        return loadAndBuildDetailResponse(session);
    }

    @Transactional
    public InterviewSessionDetailResponse startSession(Long sessionId) {
        InterviewSession session = findSessionOrThrow(sessionId);
        SecurityUtils.assertOwnerOrAdmin(session.getUserId());

        if ("PENDING".equalsIgnoreCase(session.getStatus())) {
            session.setStatus("IN_PROGRESS");
            session.setStartedAt(LocalDateTime.now());
            session = interviewSessionRepository.save(session);
        } else if (!"IN_PROGRESS".equalsIgnoreCase(session.getStatus())) {
            throw new AppException(
                    ErrorCode.BUSINESS_RULE_VIOLATION,
                    "Session cannot be started from status " + session.getStatus()
            );
        }

        return loadAndBuildDetailResponse(session);
    }

    @Transactional
    public SessionQuestionItemResponse createFollowUp(Long sessionId, Long sessionQuestionId) {
        InterviewSession session = findSessionOrThrow(sessionId);
        SecurityUtils.assertOwnerOrAdmin(session.getUserId());

        SessionQuestion parent = sessionQuestionRepository.findByIdAndSessionId(sessionQuestionId, sessionId)
                .orElseThrow(() -> new AppException(ErrorCode.RESOURCE_NOT_FOUND, "Session question not found"));

        if (Boolean.TRUE.equals(parent.getIsFollowUp())) {
            throw new AppException(
                    ErrorCode.BUSINESS_RULE_VIOLATION,
                    "Cannot create a follow-up question for an existing follow-up question"
            );
        }

        List<SessionQuestion> existingFollowUps = sessionQuestionRepository.findByParentSessionQuestionId(parent.getId());
        if (existingFollowUps != null && !existingFollowUps.isEmpty()) {
            throw new AppException(
                    ErrorCode.BUSINESS_RULE_VIOLATION,
                    "Maximum of 1 follow-up question per main question is allowed"
            );
        }

        Map<String, Object> parentSnapshot = parseSnapshot(parent.getQuestionSnapshot());
        String followUpText = extractOrGenerateFollowUpText(parent, parentSnapshot);

        List<SessionQuestion> allQuestions = sessionQuestionRepository.findBySessionIdOrderBySequenceNumberAsc(sessionId);
        int maxSeq = allQuestions.stream()
                .mapToInt(q -> q.getSequenceNumber() != null ? q.getSequenceNumber() : 0)
                .max()
                .orElse(0);

        SessionQuestion followUp = new SessionQuestion();
        followUp.setSessionId(sessionId);
        followUp.setQuestionId(null);
        followUp.setParentSessionQuestionId(parent.getId());
        followUp.setIsFollowUp(true);
        followUp.setIncludeInMainAverage(false);
        followUp.setQuestionText(followUpText);
        followUp.setQuestionSnapshot(buildFollowUpSnapshotJson(parent, parentSnapshot));
        followUp.setSequenceNumber(maxSeq + 1);
        followUp.setSourceType("FOLLOW_UP");

        SessionQuestion saved = sessionQuestionRepository.save(followUp);
        return toQuestionItemResponse(saved, Set.of());
    }

    private InterviewSession findSessionOrThrow(Long sessionId) {
        return interviewSessionRepository.findById(sessionId)
                .orElseThrow(() -> new AppException(ErrorCode.RESOURCE_NOT_FOUND, "Interview session not found"));
    }

    private InterviewSessionDetailResponse loadAndBuildDetailResponse(InterviewSession session) {
        InterviewConfig config = interviewConfigRepository.findById(session.getConfigId())
                .orElseThrow(() -> new AppException(ErrorCode.RESOURCE_NOT_FOUND, "Interview config not found"));

        String positionName = null;
        if (config.getPositionId() != null) {
            positionName = positionRepository.findById(config.getPositionId())
                    .map(Position::getPositionName)
                    .orElse(null);
        }

        String interviewTypeName = null;
        if (config.getInterviewTypeId() != null) {
            interviewTypeName = interviewTypeRepository.findById(config.getInterviewTypeId())
                    .map(InterviewType::getTypeName)
                    .orElse(null);
        }

        List<SessionQuestion> questions = sessionQuestionRepository.findBySessionIdOrderBySequenceNumberAsc(session.getId());
        return buildDetailResponse(session, config, positionName, interviewTypeName, questions);
    }

    private InterviewSessionDetailResponse buildDetailResponse(
            InterviewSession session,
            InterviewConfig config,
            String positionName,
            String interviewTypeName,
            List<SessionQuestion> questions
    ) {
        Set<Long> parentIdsWithFollowUp = new HashSet<>();
        for (SessionQuestion sq : questions) {
            if (sq.getParentSessionQuestionId() != null) {
                parentIdsWithFollowUp.add(sq.getParentSessionQuestionId());
            }
        }

        List<SessionQuestionItemResponse> questionItems = questions.stream()
                .map(sq -> toQuestionItemResponse(sq, parentIdsWithFollowUp))
                .toList();

        return new InterviewSessionDetailResponse(
                session.getId(),
                session.getSessionMode(),
                session.getTitle(),
                positionName,
                interviewTypeName,
                config.getLevel(),
                config.getDifficulty(),
                session.getStatus(),
                config.getTotalQuestions(),
                session.getTotalScore(),
                session.getStartedAt(),
                session.getEndedAt(),
                session.getCreatedAt(),
                questionItems
        );
    }

    private SessionQuestionItemResponse toQuestionItemResponse(
            SessionQuestion sq,
            Set<Long> parentIdsWithFollowUp
    ) {
        Map<String, Object> snapshot = parseSnapshot(sq.getQuestionSnapshot());
        String topicName = asString(snapshot.get("topic_name"));
        String difficulty = asString(snapshot.get("difficulty"));
        String questionType = asString(snapshot.get("question_type"));

        boolean isFollowUp = Boolean.TRUE.equals(sq.getIsFollowUp());
        boolean hasFollowUpAvailable = !isFollowUp && !parentIdsWithFollowUp.contains(sq.getId());

        return new SessionQuestionItemResponse(
                sq.getId(),
                sq.getQuestionId(),
                sq.getParentSessionQuestionId(),
                isFollowUp,
                Boolean.TRUE.equals(sq.getIncludeInMainAverage()),
                sq.getQuestionText(),
                sq.getSequenceNumber(),
                sq.getSourceType(),
                topicName,
                difficulty,
                questionType,
                hasFollowUpAvailable,
                false,
                null
        );
    }

    private String buildStandardSnapshotJson(Question q, String primaryTopicName, String primaryTopicCode) {
        Map<String, Object> snapshot = new LinkedHashMap<>();
        snapshot.put("question_code", q.getQuestionCode());
        snapshot.put("core_concepts", parseJsonStringList(q.getCoreConcepts()));
        snapshot.put("expected_keywords", parseJsonStringList(q.getExpectedKeywords()));
        snapshot.put("rubric_criteria", parseJsonStringList(q.getRubricCriteria()));
        snapshot.put("answer_outline", q.getAnswerOutline());
        snapshot.put("follow_up_questions", parseJsonStringList(q.getFollowUpQuestions()));
        snapshot.put("topic_name", primaryTopicName);
        snapshot.put("topic_code", primaryTopicCode);
        snapshot.put("difficulty", q.getDifficulty());
        snapshot.put("question_type", q.getQuestionType());
        snapshot.put("applicable_levels", parseJsonStringList(q.getApplicableLevels()));
        snapshot.put("cognitive_level", q.getCognitiveLevel());
        snapshot.put("intent", q.getIntent());
        return writeJson(snapshot);
    }

    private String buildCustomSnapshotJson(CustomQuestionInput item, String fallbackDifficulty) {
        Map<String, Object> snapshot = new LinkedHashMap<>();
        snapshot.put("core_concepts", cleanList(item.coreConcepts()));
        snapshot.put("expected_keywords", cleanList(item.expectedKeywords()));
        snapshot.put("rubric_criteria", cleanList(item.rubricCriteria()));
        snapshot.put("answer_outline", trimToNull(item.answerOutline()));
        snapshot.put("follow_up_questions", cleanList(item.followUpQuestions()));
        snapshot.put("topic_name", trimToNull(item.topicName()));
        snapshot.put("difficulty", normalizeOrDefault(item.difficulty(), fallbackDifficulty));
        snapshot.put("question_type", normalizeOrDefault(item.questionType(), "TECHNICAL"));
        return writeJson(snapshot);
    }

    private String buildFollowUpSnapshotJson(SessionQuestion parent, Map<String, Object> parentSnapshot) {
        Map<String, Object> snapshot = new LinkedHashMap<>();
        snapshot.put("core_concepts", extractStringList(parentSnapshot.get("core_concepts")));
        snapshot.put("expected_keywords", extractStringList(parentSnapshot.get("expected_keywords")));
        snapshot.put("rubric_criteria", extractStringList(parentSnapshot.get("rubric_criteria")));
        snapshot.put("answer_outline", parentSnapshot.get("answer_outline"));
        snapshot.put("follow_up_questions", List.of());
        snapshot.put("topic_name", parentSnapshot.get("topic_name"));
        snapshot.put("topic_code", parentSnapshot.get("topic_code"));
        snapshot.put("difficulty", parentSnapshot.get("difficulty"));
        snapshot.put("question_type", parentSnapshot.get("question_type"));
        snapshot.put("parent_question_text", parent.getQuestionText());
        return writeJson(snapshot);
    }

    private String extractOrGenerateFollowUpText(SessionQuestion parent, Map<String, Object> parentSnapshot) {
        List<String> followUps = extractStringList(parentSnapshot.get("follow_up_questions"));
        if (!followUps.isEmpty()) {
            return followUps.get(0);
        }
        String topicName = asString(parentSnapshot.get("topic_name"));
        if (topicName != null && !topicName.isBlank()) {
            return "Bạn có thể chia sẻ thêm một ví dụ thực tế hoặc tình huống cụ thể liên quan đến "
                    + topicName + " và phân tích các trade-off bạn đã cân nhắc không?";
        }
        return "Bạn có thể đào sâu thêm một ví dụ thực tế cụ thể và phân tích các trade-off hoặc edge case của giải pháp bạn vừa trình bày không?";
    }

    private Map<String, Object> parseSnapshot(String json) {
        if (json == null || json.isBlank()) {
            return Collections.emptyMap();
        }
        try {
            Map<String, Object> map = objectMapper.readValue(json, MAP_TYPE);
            return map != null ? map : Collections.emptyMap();
        } catch (JacksonException ex) {
            log.warn("Failed to parse question_snapshot JSON: {}", ex.getMessage());
            return Collections.emptyMap();
        }
    }

    private List<String> parseJsonStringList(String json) {
        if (json == null || json.isBlank()) {
            return List.of();
        }
        try {
            List<String> list = objectMapper.readValue(json, STRING_LIST_TYPE);
            return list != null ? list : List.of();
        } catch (JacksonException ex) {
            return List.of();
        }
    }

    private List<String> extractStringList(Object raw) {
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

    private List<String> cleanList(List<String> raw) {
        if (raw == null || raw.isEmpty()) {
            return List.of();
        }
        List<String> out = new ArrayList<>();
        for (String item : raw) {
            if (item != null && !item.isBlank()) {
                out.add(item.trim());
            }
        }
        return out;
    }

    private String writeJson(Object obj) {
        try {
            return objectMapper.writeValueAsString(obj);
        } catch (JacksonException ex) {
            throw new AppException(ErrorCode.INTERNAL_ERROR, "Failed to serialize question snapshot", ex);
        }
    }

    private String asString(Object val) {
        return val instanceof String s && !s.isBlank() ? s : null;
    }

    private String normalizeOrDefault(String value, String fallback) {
        if (value == null || value.isBlank()) {
            return fallback;
        }
        return value.trim().toUpperCase(Locale.ROOT);
    }

    private String trimToNull(String value) {
        if (value == null) {
            return null;
        }
        String trimmed = value.trim();
        return trimmed.isEmpty() ? null : trimmed;
    }

    private String resolveTitle(String customTitle, String positionName, String level) {
        String trimmed = trimToNull(customTitle);
        if (trimmed != null) {
            return trimmed;
        }
        return positionName + " (" + level + ") Mock Interview";
    }

    private String resolveCustomTitle(String customTitle) {
        String trimmed = trimToNull(customTitle);
        return trimmed != null ? trimmed : "Custom Mock Interview";
    }
}
