package com.interviewsystem.backend.evaluation.service;

import com.interviewsystem.backend.aiintegration.FastApiClient;
import com.interviewsystem.backend.answer.entity.Answer;
import com.interviewsystem.backend.answer.entity.AudioAnalysis;
import com.interviewsystem.backend.answer.entity.Transcript;
import com.interviewsystem.backend.answer.repository.AnswerRepository;
import com.interviewsystem.backend.answer.repository.AudioAnalysisRepository;
import com.interviewsystem.backend.answer.repository.TranscriptRepository;
import com.interviewsystem.backend.evaluation.entity.Evaluation;
import com.interviewsystem.backend.evaluation.repository.EvaluationRepository;
import com.interviewsystem.backend.interview.entity.InterviewSession;
import com.interviewsystem.backend.interview.entity.SessionQuestion;
import com.interviewsystem.backend.interview.repository.InterviewSessionRepository;
import com.interviewsystem.backend.interview.repository.SessionQuestionRepository;
import lombok.extern.slf4j.Slf4j;
import org.springframework.scheduling.annotation.Async;
import org.springframework.stereotype.Service;
import org.springframework.transaction.support.TransactionTemplate;
import tools.jackson.core.JacksonException;
import tools.jackson.core.type.TypeReference;
import tools.jackson.databind.ObjectMapper;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.function.Function;
import java.util.stream.Collectors;

@Slf4j
@Service
public class EvaluationAsyncRunner {

    private static final TypeReference<Map<String, Object>> MAP_TYPE_REF = new TypeReference<>() {};

    private final InterviewSessionRepository interviewSessionRepository;
    private final SessionQuestionRepository sessionQuestionRepository;
    private final AnswerRepository answerRepository;
    private final TranscriptRepository transcriptRepository;
    private final AudioAnalysisRepository audioAnalysisRepository;
    private final EvaluationRepository evaluationRepository;
    private final FastApiClient fastApiClient;
    private final ObjectMapper objectMapper;
    private final TransactionTemplate transactionTemplate;

    public EvaluationAsyncRunner(
            InterviewSessionRepository interviewSessionRepository,
            SessionQuestionRepository sessionQuestionRepository,
            AnswerRepository answerRepository,
            TranscriptRepository transcriptRepository,
            AudioAnalysisRepository audioAnalysisRepository,
            EvaluationRepository evaluationRepository,
            FastApiClient fastApiClient,
            ObjectMapper objectMapper,
            TransactionTemplate transactionTemplate
    ) {
        this.interviewSessionRepository = interviewSessionRepository;
        this.sessionQuestionRepository = sessionQuestionRepository;
        this.answerRepository = answerRepository;
        this.transcriptRepository = transcriptRepository;
        this.audioAnalysisRepository = audioAnalysisRepository;
        this.evaluationRepository = evaluationRepository;
        this.fastApiClient = fastApiClient;
        this.objectMapper = objectMapper;
        this.transactionTemplate = transactionTemplate;
    }

    @Async("aiTaskExecutor")
    public void evaluateSessionAsync(Long sessionId) {
        evaluateSession(sessionId);
    }

    public void evaluateSession(Long sessionId) {
        log.info("Starting async evaluation for sessionId={}", sessionId);
        try {
            SessionEvalContext context = transactionTemplate.execute(status -> loadSessionContext(sessionId));
            if (context == null) {
                log.warn("Session not found for async evaluation: sessionId={}", sessionId);
                return;
            }

            Map<Long, SessionQuestion> questionById = context.questions().stream()
                    .collect(Collectors.toMap(SessionQuestion::getId, Function.identity(), (a, b) -> a));

            for (SessionQuestion sq : context.questions()) {
                Answer answer = context.answerByQuestionId().get(sq.getId());
                if (answer == null) {
                    continue;
                }
                if (context.evaluatedAnswerIds().contains(answer.getId())) {
                    continue;
                }

                Transcript transcript = context.transcriptByAnswerId().get(answer.getId());
                AudioAnalysis audioAnalysis = context.audioAnalysisByAnswerId().get(answer.getId());

                Map<String, Object> payload = buildEvaluationPayload(
                        context.session(),
                        sq,
                        answer,
                        transcript,
                        audioAnalysis,
                        questionById,
                        context.answerByQuestionId(),
                        context.transcriptByAnswerId()
                );

                Map<String, Object> envelope = fastApiClient.evaluateAnswer(payload);
                Map<String, Object> data = fastApiClient.extractData(envelope);

                transactionTemplate.executeWithoutResult(status -> saveEvaluation(sq, answer, data));
            }

            transactionTemplate.executeWithoutResult(status -> finalizeSession(sessionId));
            log.info("Completed evaluation for sessionId={}", sessionId);
        } catch (Exception ex) {
            log.error("Fatal error evaluating sessionId={}: {}", sessionId, ex.getMessage(), ex);
            markSessionFailed(sessionId);
        }
    }

    public BigDecimal computeMainQuestionAverageScore(List<Evaluation> evaluations) {
        if (evaluations == null || evaluations.isEmpty()) {
            return BigDecimal.ZERO.setScale(2, RoundingMode.HALF_UP);
        }
        List<BigDecimal> mainScores = evaluations.stream()
                .filter(e -> Boolean.TRUE.equals(e.getIncludeInMainAverage()))
                .filter(e -> !Boolean.TRUE.equals(e.getIsFollowUp()))
                .map(Evaluation::getFinalScore)
                .filter(score -> score != null)
                .toList();

        if (mainScores.isEmpty()) {
            return BigDecimal.ZERO.setScale(2, RoundingMode.HALF_UP);
        }

        BigDecimal sum = mainScores.stream().reduce(BigDecimal.ZERO, BigDecimal::add);
        return sum.divide(BigDecimal.valueOf(mainScores.size()), 2, RoundingMode.HALF_UP);
    }

    private SessionEvalContext loadSessionContext(Long sessionId) {
        InterviewSession session = interviewSessionRepository.findById(sessionId).orElse(null);
        if (session == null) {
            return null;
        }
        List<SessionQuestion> questions = sessionQuestionRepository.findBySessionIdOrderBySequenceNumberAsc(sessionId);
        List<Long> questionIds = questions.stream().map(SessionQuestion::getId).toList();
        if (questionIds.isEmpty()) {
            return new SessionEvalContext(
                    session,
                    questions,
                    Collections.emptyMap(),
                    Collections.emptyMap(),
                    Collections.emptyMap(),
                    Collections.emptyList()
            );
        }

        List<Answer> answers = answerRepository.findBySessionQuestionIdIn(questionIds);
        Map<Long, Answer> answerByQuestionId = answers.stream()
                .collect(Collectors.toMap(Answer::getSessionQuestionId, Function.identity(), (a, b) -> a));

        List<Long> answerIds = answers.stream().map(Answer::getId).toList();
        if (answerIds.isEmpty()) {
            return new SessionEvalContext(
                    session,
                    questions,
                    answerByQuestionId,
                    Collections.emptyMap(),
                    Collections.emptyMap(),
                    Collections.emptyList()
            );
        }

        Map<Long, Transcript> transcriptByAnswerId = transcriptRepository.findByAnswerIdIn(answerIds).stream()
                .collect(Collectors.toMap(Transcript::getAnswerId, Function.identity(), (a, b) -> a));
        Map<Long, AudioAnalysis> audioAnalysisByAnswerId = audioAnalysisRepository.findByAnswerIdIn(answerIds).stream()
                .collect(Collectors.toMap(AudioAnalysis::getAnswerId, Function.identity(), (a, b) -> a));
        List<Long> evaluatedAnswerIds = evaluationRepository.findByAnswerIdIn(answerIds).stream()
                .map(Evaluation::getAnswerId)
                .toList();

        return new SessionEvalContext(
                session,
                questions,
                answerByQuestionId,
                transcriptByAnswerId,
                audioAnalysisByAnswerId,
                evaluatedAnswerIds
        );
    }

    private Map<String, Object> buildEvaluationPayload(
            InterviewSession session,
            SessionQuestion sq,
            Answer answer,
            Transcript transcript,
            AudioAnalysis audioAnalysis,
            Map<Long, SessionQuestion> questionById,
            Map<Long, Answer> answerByQuestionId,
            Map<Long, Transcript> transcriptByAnswerId
    ) {
        Map<String, Object> snapshot = parseJsonMap(sq.getQuestionSnapshot());
        String sessionMode = session.getSessionMode() != null ? session.getSessionMode().toUpperCase() : "STANDARD";
        boolean isCustom = "CUSTOM".equals(sessionMode);
        boolean isFollowUp = Boolean.TRUE.equals(sq.getIsFollowUp());

        Map<String, Object> payload = new LinkedHashMap<>();
        payload.put("session_mode", sessionMode);
        payload.put("question_id", isCustom || sq.getQuestionId() == null ? null : String.valueOf(sq.getQuestionId()));
        payload.put("question_text", sq.getQuestionText());

        String questionType = firstNonBlank(
                asString(snapshot.get("question_type")),
                asString(snapshot.get("questionType"))
        );
        payload.put("question_type", questionType != null ? questionType : "TECHNICAL");

        String targetLevel = firstNonBlank(
                asString(snapshot.get("target_level")),
                asString(snapshot.get("targetLevel")),
                asString(snapshot.get("level"))
        );
        if (targetLevel != null) {
            payload.put("target_level", targetLevel);
        }

        String difficulty = asString(snapshot.get("difficulty"));
        if (difficulty != null && !difficulty.isBlank()) {
            payload.put("difficulty", difficulty);
        }

        payload.put("core_concepts", firstNonEmptyStringList(snapshot.get("core_concepts"), snapshot.get("coreConcepts")));
        payload.put("expected_keywords", firstNonEmptyStringList(snapshot.get("expected_keywords"), snapshot.get("expectedKeywords")));
        payload.put("rubric_criteria", firstNonEmptyStringList(snapshot.get("rubric_criteria"), snapshot.get("rubricCriteria")));

        String answerOutline = firstNonBlank(
                asString(snapshot.get("answer_outline")),
                asString(snapshot.get("answerOutline"))
        );
        if (answerOutline != null) {
            payload.put("answer_outline", answerOutline);
        }

        payload.put("transcript", resolveTranscriptText(answer, transcript));
        payload.put("is_follow_up", isFollowUp);

        if (isFollowUp && sq.getParentSessionQuestionId() != null) {
            SessionQuestion parentQuestion = questionById.get(sq.getParentSessionQuestionId());
            if (parentQuestion != null) {
                payload.put("parent_question_text", parentQuestion.getQuestionText());
                Answer parentAnswer = answerByQuestionId.get(parentQuestion.getId());
                if (parentAnswer != null) {
                    Transcript parentTranscript = transcriptByAnswerId.get(parentAnswer.getId());
                    String parentText = resolveTranscriptText(parentAnswer, parentTranscript);
                    if (!parentText.isBlank()) {
                        payload.put("parent_transcript", parentText);
                    }
                }
            }
        }

        Map<String, Object> audioMetrics = buildAudioMetrics(audioAnalysis);
        if (audioMetrics != null && !audioMetrics.isEmpty()) {
            payload.put("audio_metrics", audioMetrics);
        }

        return payload;
    }

    private void saveEvaluation(SessionQuestion sq, Answer answer, Map<String, Object> data) {
        Evaluation evaluation = evaluationRepository.findByAnswerId(answer.getId())
                .orElseGet(() -> {
                    Evaluation created = new Evaluation();
                    created.setAnswerId(answer.getId());
                    return created;
                });

        Map<String, Object> contentEval = asMap(data.get("content_evaluation"));
        Map<String, Object> commFeedback = asMap(data.get("communication_feedback"));
        Map<String, Object> meta = asMap(data.get("meta"));

        String gateDecision = asString(data.get("gate_decision"));
        evaluation.setGateDecision(gateDecision != null && !gateDecision.isBlank() ? gateDecision : "ANSWER");
        evaluation.setGateReason(asString(data.get("gate_reason")));

        boolean isFollowUp = Boolean.TRUE.equals(sq.getIsFollowUp());
        boolean includeInMainAverage = !isFollowUp && !Boolean.FALSE.equals(sq.getIncludeInMainAverage());
        evaluation.setIsFollowUp(isFollowUp);
        evaluation.setIncludeInMainAverage(includeInMainAverage);

        if (contentEval != null) {
            evaluation.setContentScore(toBigDecimal(contentEval.get("content_score"), 2));
            evaluation.setRelevanceScore(toBigDecimal(contentEval.get("relevance_score"), 2));
            evaluation.setKeywordScore(toBigDecimal(contentEval.get("keyword_score"), 2));
            evaluation.setCompletenessScore(toBigDecimal(contentEval.get("completeness_score"), 2));
            evaluation.setFinalScore(toBigDecimal(contentEval.get("final_score"), 2));
            evaluation.setSemanticRelevanceScore(toBigDecimal(contentEval.get("semantic_relevance_score"), 4));
            evaluation.setSemanticRelevanceSignal(asString(contentEval.get("semantic_relevance_signal")));
            evaluation.setCriteriaScoresJson(toJsonQuietly(contentEval.get("criteria_scores")));
            evaluation.setConceptChecksJson(toJsonQuietly(contentEval.get("concept_checks")));
            evaluation.setEvidenceJson(toJsonQuietly(contentEval.get("evidence")));
            evaluation.setStrengthsJson(toJsonQuietly(contentEval.get("strengths")));
            evaluation.setImprovementsJson(toJsonQuietly(contentEval.get("improvements")));
        }

        evaluation.setCommunicationFeedbackJson(toJsonQuietly(commFeedback));
        evaluation.setWarningsJson(toJsonQuietly(data.get("warnings")));

        if (meta != null) {
            evaluation.setModelVersion(asString(meta.get("model_version")));
            evaluation.setPipelineVersion(asString(meta.get("pipeline_version")));
            evaluation.setPromptVersion(asString(meta.get("prompt_version")));
            evaluation.setRubricVersion(asString(meta.get("rubric_version")));
        }

        evaluation.setEvaluatedAt(LocalDateTime.now());
        evaluationRepository.save(evaluation);
    }

    private void finalizeSession(Long sessionId) {
        InterviewSession session = interviewSessionRepository.findById(sessionId).orElse(null);
        if (session == null) {
            return;
        }
        List<Long> questionIds = sessionQuestionRepository.findBySessionIdOrderBySequenceNumberAsc(sessionId).stream()
                .map(SessionQuestion::getId)
                .toList();
        List<Long> answerIds = questionIds.isEmpty()
                ? Collections.emptyList()
                : answerRepository.findBySessionQuestionIdIn(questionIds).stream()
                .map(Answer::getId)
                .toList();
        List<Evaluation> evaluations = answerIds.isEmpty()
                ? Collections.emptyList()
                : evaluationRepository.findByAnswerIdIn(answerIds);

        BigDecimal mainAverage = computeMainQuestionAverageScore(evaluations);
        session.setTotalScore(mainAverage);
        if (session.getEndedAt() == null) {
            session.setEndedAt(LocalDateTime.now());
        }
        session.setStatus("COMPLETED");
        interviewSessionRepository.save(session);
    }

    private void markSessionFailed(Long sessionId) {
        try {
            transactionTemplate.executeWithoutResult(status ->
                    interviewSessionRepository.findById(sessionId).ifPresent(session -> {
                        session.setStatus("FAILED");
                        interviewSessionRepository.save(session);
                    })
            );
        } catch (Exception ex) {
            log.error("Failed to mark sessionId={} as FAILED: {}", sessionId, ex.getMessage());
        }
    }

    private String resolveTranscriptText(Answer answer, Transcript transcript) {
        if (transcript != null && transcript.getEditedText() != null && !transcript.getEditedText().isBlank()) {
            return transcript.getEditedText();
        }
        if (answer != null && answer.getSubmittedText() != null && !answer.getSubmittedText().isBlank()) {
            return answer.getSubmittedText();
        }
        if (transcript != null && transcript.getRawText() != null && !transcript.getRawText().isBlank()) {
            return transcript.getRawText();
        }
        return "";
    }

    private Map<String, Object> buildAudioMetrics(AudioAnalysis audioAnalysis) {
        if (audioAnalysis == null || !Boolean.TRUE.equals(audioAnalysis.getAvailable())) {
            return null;
        }
        if (audioAnalysis.getRawMetricsJson() != null && !audioAnalysis.getRawMetricsJson().isBlank()) {
            Map<String, Object> raw = parseJsonMap(audioAnalysis.getRawMetricsJson());
            if (!raw.isEmpty()) {
                return raw;
            }
        }
        Map<String, Object> metrics = new LinkedHashMap<>();
        putIfNotNull(metrics, "wpm", audioAnalysis.getSpeakingRateWpm());
        putIfNotNull(metrics, "audio_duration_sec", audioAnalysis.getAudioDurationSec());
        putIfNotNull(metrics, "speech_duration_sec", audioAnalysis.getSpeechDurationSec());
        putIfNotNull(metrics, "silence_ratio", audioAnalysis.getSilenceRatio());
        putIfNotNull(metrics, "long_pause_count", audioAnalysis.getLongPauseCount());
        putIfNotNull(metrics, "long_pause_duration_sec", audioAnalysis.getLongPauseDurationSec());
        putIfNotNull(metrics, "filler_word_count", audioAnalysis.getFillerWordCount());
        putIfNotNull(metrics, "filler_word_ratio", audioAnalysis.getFillerWordRatio());
        putIfNotNull(metrics, "pitch_mean_hz", audioAnalysis.getPitchMeanHz());
        putIfNotNull(metrics, "pitch_std_hz", audioAnalysis.getPitchStdHz());
        putIfNotNull(metrics, "rms_mean", audioAnalysis.getRmsMean());
        putIfNotNull(metrics, "rms_std", audioAnalysis.getRmsStd());
        return metrics;
    }

    private void putIfNotNull(Map<String, Object> map, String key, Object value) {
        if (value != null) {
            map.put(key, value);
        }
    }

    private Map<String, Object> parseJsonMap(String json) {
        if (json == null || json.isBlank()) {
            return Collections.emptyMap();
        }
        try {
            Map<String, Object> parsed = objectMapper.readValue(json, MAP_TYPE_REF);
            return parsed != null ? parsed : Collections.emptyMap();
        } catch (JacksonException ex) {
            log.warn("Failed to parse JSON map: {}", ex.getMessage());
            return Collections.emptyMap();
        }
    }

    private String toJsonQuietly(Object value) {
        if (value == null) {
            return null;
        }
        try {
            return objectMapper.writeValueAsString(value);
        } catch (JacksonException ex) {
            log.warn("Failed to serialize JSON value: {}", ex.getMessage());
            return null;
        }
    }

    @SuppressWarnings("unchecked")
    private Map<String, Object> asMap(Object value) {
        if (value instanceof Map<?, ?> map) {
            return (Map<String, Object>) map;
        }
        return null;
    }

    private List<String> firstNonEmptyStringList(Object primary, Object fallback) {
        List<String> list = asStringList(primary);
        if (!list.isEmpty()) {
            return list;
        }
        return asStringList(fallback);
    }

    private List<String> asStringList(Object value) {
        if (!(value instanceof List<?> list)) {
            return Collections.emptyList();
        }
        List<String> result = new ArrayList<>();
        for (Object item : list) {
            if (item instanceof String s && !s.isBlank()) {
                result.add(s.trim());
            }
        }
        return result;
    }

    private String firstNonBlank(String... values) {
        for (String value : values) {
            if (value != null && !value.isBlank()) {
                return value.trim();
            }
        }
        return null;
    }

    private String asString(Object value) {
        if (value instanceof String s) {
            return s;
        }
        return value != null ? String.valueOf(value) : null;
    }

    private BigDecimal toBigDecimal(Object value, int scale) {
        if (value == null) {
            return null;
        }
        try {
            BigDecimal number;
            if (value instanceof BigDecimal bd) {
                number = bd;
            } else if (value instanceof Number n) {
                number = BigDecimal.valueOf(n.doubleValue());
            } else {
                number = new BigDecimal(value.toString().trim());
            }
            return number.setScale(scale, RoundingMode.HALF_UP);
        } catch (NumberFormatException ex) {
            return null;
        }
    }

    private record SessionEvalContext(
            InterviewSession session,
            List<SessionQuestion> questions,
            Map<Long, Answer> answerByQuestionId,
            Map<Long, Transcript> transcriptByAnswerId,
            Map<Long, AudioAnalysis> audioAnalysisByAnswerId,
            List<Long> evaluatedAnswerIds
    ) {
    }
}
