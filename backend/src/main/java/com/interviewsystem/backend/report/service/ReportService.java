package com.interviewsystem.backend.report.service;

import com.interviewsystem.backend.aiintegration.FastApiClient;
import com.interviewsystem.backend.answer.entity.Answer;
import com.interviewsystem.backend.answer.entity.AudioAnalysis;
import com.interviewsystem.backend.answer.entity.Transcript;
import com.interviewsystem.backend.answer.repository.AnswerRepository;
import com.interviewsystem.backend.answer.repository.AudioAnalysisRepository;
import com.interviewsystem.backend.answer.repository.TranscriptRepository;
import com.interviewsystem.backend.catalog.entity.InterviewType;
import com.interviewsystem.backend.catalog.entity.Position;
import com.interviewsystem.backend.catalog.repository.InterviewTypeRepository;
import com.interviewsystem.backend.catalog.repository.PositionRepository;
import com.interviewsystem.backend.common.dto.PageResponse;
import com.interviewsystem.backend.common.exception.AppException;
import com.interviewsystem.backend.common.exception.ErrorCode;
import com.interviewsystem.backend.common.security.SecurityUtils;
import com.interviewsystem.backend.evaluation.entity.Evaluation;
import com.interviewsystem.backend.evaluation.repository.EvaluationRepository;
import com.interviewsystem.backend.interview.entity.InterviewConfig;
import com.interviewsystem.backend.interview.entity.InterviewSession;
import com.interviewsystem.backend.interview.entity.SessionQuestion;
import com.interviewsystem.backend.interview.repository.InterviewConfigRepository;
import com.interviewsystem.backend.interview.repository.InterviewSessionRepository;
import com.interviewsystem.backend.interview.repository.SessionQuestionRepository;
import com.interviewsystem.backend.report.dto.CommunicationFeedbackDto;
import com.interviewsystem.backend.report.dto.ConceptCheckDto;
import com.interviewsystem.backend.report.dto.ContentEvaluationDto;
import com.interviewsystem.backend.report.dto.CriterionScoreDto;
import com.interviewsystem.backend.report.dto.DashboardSummaryResponse;
import com.interviewsystem.backend.report.dto.DeliveryMetricsDto;
import com.interviewsystem.backend.report.dto.HistoryItemResponse;
import com.interviewsystem.backend.report.dto.ProgressResponse;
import com.interviewsystem.backend.report.dto.ReportQuestionItemDto;
import com.interviewsystem.backend.report.dto.SessionReportResponse;
import com.interviewsystem.backend.report.dto.TopicBreakdownItemDto;
import com.interviewsystem.backend.report.entity.SessionReport;
import com.interviewsystem.backend.report.repository.SessionReportRepository;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.support.TransactionTemplate;
import tools.jackson.core.JacksonException;
import tools.jackson.core.type.TypeReference;
import tools.jackson.databind.ObjectMapper;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.time.Duration;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.Collection;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Objects;
import java.util.Optional;
import java.util.Set;
import java.util.function.Function;
import java.util.stream.Collectors;

@Slf4j
@Service
public class ReportService {

    private static final TypeReference<Map<String, Object>> MAP_TYPE = new TypeReference<>() {};
    private static final TypeReference<List<Map<String, Object>>> MAP_LIST_TYPE = new TypeReference<>() {};
    private static final TypeReference<List<String>> STRING_LIST_TYPE = new TypeReference<>() {};
    private static final DateTimeFormatter DATE_FORMATTER = DateTimeFormatter.ISO_LOCAL_DATE;
    private static final BigDecimal ZERO_SCORE = BigDecimal.ZERO.setScale(2, RoundingMode.HALF_UP);
    private static final String DEFAULT_TOPIC_NAME = "Tổng quát";

    private final SessionReportRepository sessionReportRepository;
    private final InterviewSessionRepository interviewSessionRepository;
    private final InterviewConfigRepository interviewConfigRepository;
    private final SessionQuestionRepository sessionQuestionRepository;
    private final AnswerRepository answerRepository;
    private final TranscriptRepository transcriptRepository;
    private final AudioAnalysisRepository audioAnalysisRepository;
    private final EvaluationRepository evaluationRepository;
    private final PositionRepository positionRepository;
    private final InterviewTypeRepository interviewTypeRepository;
    private final FastApiClient fastApiClient;
    private final ObjectMapper objectMapper;
    private final TransactionTemplate transactionTemplate;

    public ReportService(
            SessionReportRepository sessionReportRepository,
            InterviewSessionRepository interviewSessionRepository,
            InterviewConfigRepository interviewConfigRepository,
            SessionQuestionRepository sessionQuestionRepository,
            AnswerRepository answerRepository,
            TranscriptRepository transcriptRepository,
            AudioAnalysisRepository audioAnalysisRepository,
            EvaluationRepository evaluationRepository,
            PositionRepository positionRepository,
            InterviewTypeRepository interviewTypeRepository,
            FastApiClient fastApiClient,
            ObjectMapper objectMapper,
            TransactionTemplate transactionTemplate
    ) {
        this.sessionReportRepository = sessionReportRepository;
        this.interviewSessionRepository = interviewSessionRepository;
        this.interviewConfigRepository = interviewConfigRepository;
        this.sessionQuestionRepository = sessionQuestionRepository;
        this.answerRepository = answerRepository;
        this.transcriptRepository = transcriptRepository;
        this.audioAnalysisRepository = audioAnalysisRepository;
        this.evaluationRepository = evaluationRepository;
        this.positionRepository = positionRepository;
        this.interviewTypeRepository = interviewTypeRepository;
        this.fastApiClient = fastApiClient;
        this.objectMapper = objectMapper;
        this.transactionTemplate = transactionTemplate;
    }

    /**
     * Builds or retrieves the full report for an interview session.
     * Deliberately NOT @Transactional so FastApiClient.generateReportInsights() runs outside any DB transaction.
     */
    public SessionReportResponse getSessionReport(Long sessionId) {
        InterviewSession session = interviewSessionRepository.findById(sessionId)
                .orElseThrow(() -> new AppException(ErrorCode.RESOURCE_NOT_FOUND, "Interview session not found"));
        SecurityUtils.assertOwnerOrAdmin(session.getUserId());

        InterviewConfig config = session.getConfigId() != null
                ? interviewConfigRepository.findById(session.getConfigId()).orElse(null)
                : null;
        String positionName = config != null && config.getPositionId() != null
                ? positionRepository.findById(config.getPositionId()).map(Position::getPositionName).orElse(null)
                : null;
        String interviewTypeName = config != null && config.getInterviewTypeId() != null
                ? interviewTypeRepository.findById(config.getInterviewTypeId()).map(InterviewType::getTypeName).orElse(null)
                : null;

        List<SessionQuestion> questions = sessionQuestionRepository.findBySessionIdOrderBySequenceNumberAsc(sessionId);
        List<Long> questionIds = questions.stream().map(SessionQuestion::getId).toList();

        List<Answer> answers = questionIds.isEmpty()
                ? Collections.emptyList()
                : answerRepository.findBySessionQuestionIdIn(questionIds);
        Map<Long, Answer> answerByQuestionId = answers.stream()
                .collect(Collectors.toMap(Answer::getSessionQuestionId, Function.identity(), (a, b) -> a));

        List<Long> answerIds = answers.stream().map(Answer::getId).toList();
        Map<Long, Transcript> transcriptByAnswerId = answerIds.isEmpty()
                ? Collections.emptyMap()
                : transcriptRepository.findByAnswerIdIn(answerIds).stream()
                .collect(Collectors.toMap(Transcript::getAnswerId, Function.identity(), (a, b) -> a));
        Map<Long, AudioAnalysis> audioByAnswerId = answerIds.isEmpty()
                ? Collections.emptyMap()
                : audioAnalysisRepository.findByAnswerIdIn(answerIds).stream()
                .collect(Collectors.toMap(AudioAnalysis::getAnswerId, Function.identity(), (a, b) -> a));
        List<Evaluation> evaluations = answerIds.isEmpty()
                ? Collections.emptyList()
                : evaluationRepository.findByAnswerIdIn(answerIds);
        Map<Long, Evaluation> evalByAnswerId = evaluations.stream()
                .collect(Collectors.toMap(Evaluation::getAnswerId, Function.identity(), (a, b) -> a));

        // Deterministic score calculation per DEC-007 (never overridden by LLM)
        BigDecimal mainQuestionAverageScore = computeMainQuestionAverageScore(evaluations);
        List<TopicBreakdownItemDto> topicBreakdown = computeTopicBreakdown(questions, answerByQuestionId, evalByAnswerId);
        Map<String, Object> deliverySummary = computeDeliverySummary(audioByAnswerId.values());

        int totalQuestionsAnswered = answers.size();
        int totalQuestions = config != null && config.getTotalQuestions() != null
                ? config.getTotalQuestions()
                : questions.size();
        Long durationSeconds = computeDurationSeconds(session, answers);

        SessionReport persistedReport = sessionReportRepository.findBySessionId(sessionId).orElse(null);

        String overallFeedback;
        List<String> strengths;
        List<String> weaknesses;
        List<String> recommendations;
        String communicationSummary;
        LocalDateTime generatedAt;

        if (persistedReport != null) {
            overallFeedback = persistedReport.getOverallFeedback() != null ? persistedReport.getOverallFeedback() : "";
            strengths = parseStringList(persistedReport.getStrengthsJson());
            weaknesses = parseStringList(persistedReport.getWeaknessesJson());
            recommendations = parseStringList(persistedReport.getRecommendationsJson());
            communicationSummary = persistedReport.getCommunicationSummary();
            generatedAt = persistedReport.getGeneratedAt() != null
                    ? persistedReport.getGeneratedAt()
                    : LocalDateTime.now();

            Map<String, Object> storedDelivery = parseJsonMap(persistedReport.getDeliverySummaryJson());
            if (!storedDelivery.isEmpty() && storedDelivery.get("summaryText") != null) {
                deliverySummary.put("summaryText", storedDelivery.get("summaryText"));
            }
        } else if ("COMPLETED".equalsIgnoreCase(session.getStatus()) || !evaluations.isEmpty()) {
            // Generate AI insights OUTSIDE any DB transaction, with graceful deterministic fallback
            InsightsResult insights = generateInsightsWithFallback(
                    session,
                    config,
                    positionName,
                    questions,
                    answerByQuestionId,
                    audioByAnswerId,
                    evalByAnswerId,
                    mainQuestionAverageScore,
                    topicBreakdown,
                    deliverySummary
            );

            if (insights.deliverySummaryText() != null && !insights.deliverySummaryText().isBlank()) {
                deliverySummary.put("summaryText", insights.deliverySummaryText());
            }

            SessionReport saved = persistReportInTransaction(
                    sessionId,
                    mainQuestionAverageScore,
                    totalQuestionsAnswered,
                    topicBreakdown,
                    deliverySummary,
                    insights
            );

            overallFeedback = saved.getOverallFeedback();
            strengths = parseStringList(saved.getStrengthsJson());
            weaknesses = parseStringList(saved.getWeaknessesJson());
            recommendations = parseStringList(saved.getRecommendationsJson());
            communicationSummary = saved.getCommunicationSummary();
            generatedAt = saved.getGeneratedAt() != null ? saved.getGeneratedAt() : LocalDateTime.now();
        } else {
            InsightsResult fallback = buildDeterministicFallbackInsights(
                    mainQuestionAverageScore,
                    evaluations,
                    topicBreakdown,
                    deliverySummary
            );
            overallFeedback = fallback.overallFeedback();
            strengths = fallback.strengths();
            weaknesses = fallback.weaknesses();
            recommendations = fallback.recommendations();
            communicationSummary = fallback.communicationSummary();
            generatedAt = LocalDateTime.now();
        }

        List<ReportQuestionItemDto> items = buildQuestionItems(
                questions,
                answerByQuestionId,
                transcriptByAnswerId,
                audioByAnswerId,
                evalByAnswerId
        );

        return new SessionReportResponse(
                session.getId(),
                session.getSessionMode(),
                session.getTitle(),
                positionName,
                config != null ? config.getLevel() : "JUNIOR",
                interviewTypeName,
                mainQuestionAverageScore,
                totalQuestionsAnswered,
                totalQuestions,
                durationSeconds,
                overallFeedback,
                strengths,
                weaknesses,
                recommendations,
                topicBreakdown,
                deliverySummary,
                communicationSummary,
                generatedAt,
                items
        );
    }

    @Transactional(readOnly = true)
    public PageResponse<HistoryItemResponse> getHistory(int page, int size, Long positionId, String sessionMode) {
        Long userId = SecurityUtils.currentUserId();
        int safePage = Math.max(page, 0);
        int safeSize = Math.min(Math.max(size, 1), 100);

        List<InterviewSession> allSessions = interviewSessionRepository.findByUserIdOrderByCreatedAtDesc(userId);
        if (allSessions.isEmpty()) {
            return new PageResponse<>(List.of(), safePage, safeSize, 0, 0);
        }

        Map<Long, InterviewConfig> configById = loadConfigsById(allSessions);
        Map<Long, Position> positionById = loadPositionsById(configById.values());

        String normalizedMode = sessionMode != null && !sessionMode.isBlank()
                ? sessionMode.trim().toUpperCase(Locale.ROOT)
                : null;

        List<HistoryItemResponse> filtered = allSessions.stream()
                .filter(s -> {
                    if (normalizedMode != null && !normalizedMode.equalsIgnoreCase(s.getSessionMode())) {
                        return false;
                    }
                    if (positionId != null) {
                        InterviewConfig cfg = configById.get(s.getConfigId());
                        return cfg != null && positionId.equals(cfg.getPositionId());
                    }
                    return true;
                })
                .map(s -> toHistoryItem(s, configById.get(s.getConfigId()), positionById))
                .toList();

        long totalElements = filtered.size();
        int totalPages = totalElements == 0 ? 0 : (int) Math.ceil((double) totalElements / safeSize);
        int fromIndex = safePage * safeSize;
        if (fromIndex >= filtered.size()) {
            return new PageResponse<>(List.of(), safePage, safeSize, totalElements, totalPages);
        }
        int toIndex = Math.min(fromIndex + safeSize, filtered.size());
        return new PageResponse<>(filtered.subList(fromIndex, toIndex), safePage, safeSize, totalElements, totalPages);
    }

    @Transactional(readOnly = true)
    public ProgressResponse getProgress(int days) {
        Long userId = SecurityUtils.currentUserId();
        int safeDays = days <= 0 ? 30 : Math.min(days, 365);
        LocalDateTime cutoff = LocalDateTime.now().minusDays(safeDays);

        List<InterviewSession> allSessions = interviewSessionRepository.findByUserIdOrderByCreatedAtDesc(userId);
        List<InterviewSession> allCompleted = allSessions.stream()
                .filter(s -> "COMPLETED".equalsIgnoreCase(s.getStatus()))
                .toList();

        int practiceStreakDays = computePracticeStreakDays(allCompleted);

        List<InterviewSession> windowCompleted = allCompleted.stream()
                .filter(s -> {
                    LocalDateTime ts = effectiveTimestamp(s);
                    return ts != null && !ts.isBefore(cutoff);
                })
                .toList();

        if (windowCompleted.isEmpty()) {
            return new ProgressResponse(0, ZERO_SCORE, ZERO_SCORE, practiceStreakDays, List.of(), List.of(), List.of());
        }

        Map<Long, InterviewConfig> configById = loadConfigsById(windowCompleted);
        Map<Long, Position> positionById = loadPositionsById(configById.values());

        List<BigDecimal> scores = windowCompleted.stream()
                .map(InterviewSession::getTotalScore)
                .filter(Objects::nonNull)
                .toList();

        BigDecimal averageScore = averageBigDecimals(scores, 2);
        BigDecimal bestScore = scores.stream()
                .max(Comparator.naturalOrder())
                .map(s -> s.setScale(2, RoundingMode.HALF_UP))
                .orElse(ZERO_SCORE);

        List<ProgressResponse.TrendItem> trend = windowCompleted.stream()
                .sorted(Comparator.comparing(this::effectiveTimestamp, Comparator.nullsLast(Comparator.naturalOrder())))
                .map(s -> {
                    InterviewConfig cfg = configById.get(s.getConfigId());
                    String posName = cfg != null && cfg.getPositionId() != null && positionById.containsKey(cfg.getPositionId())
                            ? positionById.get(cfg.getPositionId()).getPositionName()
                            : null;
                    LocalDateTime ts = effectiveTimestamp(s);
                    String dateStr = ts != null ? ts.toLocalDate().format(DATE_FORMATTER) : "";
                    BigDecimal score = s.getTotalScore() != null
                            ? s.getTotalScore().setScale(2, RoundingMode.HALF_UP)
                            : ZERO_SCORE;
                    return new ProgressResponse.TrendItem(s.getId(), dateStr, score, s.getTitle(), posName);
                })
                .toList();

        List<TopicBreakdownItemDto> topicMastery = computeTopicMasteryAcrossSessions(windowCompleted);
        List<String> weakestTopics = topicMastery.stream()
                .sorted(Comparator.comparing(TopicBreakdownItemDto::averageScore))
                .limit(5)
                .map(TopicBreakdownItemDto::topicName)
                .toList();

        return new ProgressResponse(
                windowCompleted.size(),
                averageScore,
                bestScore,
                practiceStreakDays,
                trend,
                topicMastery,
                weakestTopics
        );
    }

    @Transactional(readOnly = true)
    public DashboardSummaryResponse getDashboardSummary() {
        Long userId = SecurityUtils.currentUserId();
        List<InterviewSession> allSessions = interviewSessionRepository.findByUserIdOrderByCreatedAtDesc(userId);

        if (allSessions.isEmpty()) {
            return new DashboardSummaryResponse(
                    0,
                    ZERO_SCORE,
                    0,
                    List.of(),
                    defaultSkillBars(),
                    List.of()
            );
        }

        Map<Long, InterviewConfig> configById = loadConfigsById(allSessions);
        Map<Long, Position> positionById = loadPositionsById(configById.values());

        List<InterviewSession> completedSessions = allSessions.stream()
                .filter(s -> "COMPLETED".equalsIgnoreCase(s.getStatus()))
                .toList();

        List<BigDecimal> completedScores = completedSessions.stream()
                .map(InterviewSession::getTotalScore)
                .filter(Objects::nonNull)
                .toList();
        BigDecimal averageScore = averageBigDecimals(completedScores, 2);

        List<HistoryItemResponse> recentSessions = allSessions.stream()
                .limit(5)
                .map(s -> toHistoryItem(s, configById.get(s.getConfigId()), positionById))
                .toList();

        List<SessionQuestion> allQuestions = new ArrayList<>();
        for (InterviewSession s : allSessions) {
            allQuestions.addAll(sessionQuestionRepository.findBySessionIdOrderBySequenceNumberAsc(s.getId()));
        }
        List<Long> allQuestionIds = allQuestions.stream().map(SessionQuestion::getId).toList();
        List<Answer> allAnswers = allQuestionIds.isEmpty()
                ? Collections.emptyList()
                : answerRepository.findBySessionQuestionIdIn(allQuestionIds);
        int totalQuestionsAnswered = allAnswers.size();

        List<Long> allAnswerIds = allAnswers.stream().map(Answer::getId).toList();
        List<Evaluation> allEvaluations = allAnswerIds.isEmpty()
                ? Collections.emptyList()
                : evaluationRepository.findByAnswerIdIn(allAnswerIds);

        List<Evaluation> mainEvaluations = allEvaluations.stream()
                .filter(this::isMainEvaluation)
                .toList();

        List<DashboardSummaryResponse.SkillBar> skillBars = List.of(
                new DashboardSummaryResponse.SkillBar("Content", averageNonNull(mainEvaluations, Evaluation::getContentScore)),
                new DashboardSummaryResponse.SkillBar("Relevance", averageNonNull(mainEvaluations, Evaluation::getRelevanceScore)),
                new DashboardSummaryResponse.SkillBar("Keyword Coverage", averageNonNull(mainEvaluations, Evaluation::getKeywordScore)),
                new DashboardSummaryResponse.SkillBar("Completeness", averageNonNull(mainEvaluations, Evaluation::getCompletenessScore))
        );

        Map<Long, Answer> answerByQuestionId = allAnswers.stream()
                .collect(Collectors.toMap(Answer::getSessionQuestionId, Function.identity(), (a, b) -> a));
        Map<Long, Evaluation> evalByAnswerId = allEvaluations.stream()
                .collect(Collectors.toMap(Evaluation::getAnswerId, Function.identity(), (a, b) -> a));

        List<TopicBreakdownItemDto> topicMastery = computeTopicBreakdown(allQuestions, answerByQuestionId, evalByAnswerId);
        List<DashboardSummaryResponse.RecommendedTopic> recommendedTopics = topicMastery.stream()
                .sorted(Comparator.comparing(TopicBreakdownItemDto::averageScore))
                .limit(4)
                .map(t -> new DashboardSummaryResponse.RecommendedTopic(
                        t.topicName(),
                        t.averageScore(),
                        buildRecommendedTopicReason(t)
                ))
                .toList();

        return new DashboardSummaryResponse(
                allSessions.size(),
                averageScore,
                totalQuestionsAnswered,
                recentSessions,
                skillBars,
                recommendedTopics
        );
    }

    public BigDecimal computeMainQuestionAverageScore(Collection<Evaluation> evaluations) {
        if (evaluations == null || evaluations.isEmpty()) {
            return ZERO_SCORE;
        }
        List<BigDecimal> mainScores = evaluations.stream()
                .filter(this::isMainEvaluation)
                .map(Evaluation::getFinalScore)
                .filter(Objects::nonNull)
                .toList();
        return averageBigDecimals(mainScores, 2);
    }

    private boolean isMainEvaluation(Evaluation eval) {
        return eval != null
                && Boolean.TRUE.equals(eval.getIncludeInMainAverage())
                && !Boolean.TRUE.equals(eval.getIsFollowUp());
    }

    private List<TopicBreakdownItemDto> computeTopicBreakdown(
            List<SessionQuestion> questions,
            Map<Long, Answer> answerByQuestionId,
            Map<Long, Evaluation> evalByAnswerId
    ) {
        Map<String, List<BigDecimal>> scoresByTopic = new LinkedHashMap<>();

        for (SessionQuestion sq : questions) {
            Answer answer = answerByQuestionId.get(sq.getId());
            if (answer == null) {
                continue;
            }
            Evaluation eval = evalByAnswerId.get(answer.getId());
            if (!isMainEvaluation(eval) || eval.getFinalScore() == null) {
                continue;
            }
            Map<String, Object> snapshot = parseJsonMap(sq.getQuestionSnapshot());
            String topicName = firstNonBlank(
                    asString(snapshot.get("topic_name")),
                    asString(snapshot.get("topicName")),
                    DEFAULT_TOPIC_NAME
            );
            scoresByTopic.computeIfAbsent(topicName, k -> new ArrayList<>()).add(eval.getFinalScore());
        }

        return scoresByTopic.entrySet().stream()
                .map(entry -> new TopicBreakdownItemDto(
                        entry.getKey(),
                        averageBigDecimals(entry.getValue(), 2),
                        entry.getValue().size()
                ))
                .sorted(Comparator.comparing(TopicBreakdownItemDto::averageScore).reversed())
                .toList();
    }

    private Map<String, Object> computeDeliverySummary(Collection<AudioAnalysis> audioAnalyses) {
        List<AudioAnalysis> availableList = audioAnalyses.stream()
                .filter(a -> a != null && Boolean.TRUE.equals(a.getAvailable()))
                .toList();

        Map<String, Object> summary = new LinkedHashMap<>();
        summary.put("available", !availableList.isEmpty());
        summary.put("analyzedAudioCount", availableList.size());

        if (availableList.isEmpty()) {
            summary.put("averageWpm", null);
            summary.put("totalFillerWords", 0);
            summary.put("averageSilenceRatio", null);
            summary.put("totalLongPauses", 0);
            return summary;
        }

        List<BigDecimal> wpms = availableList.stream()
                .map(AudioAnalysis::getSpeakingRateWpm)
                .filter(Objects::nonNull)
                .toList();
        List<BigDecimal> silenceRatios = availableList.stream()
                .map(AudioAnalysis::getSilenceRatio)
                .filter(Objects::nonNull)
                .toList();
        int totalFillers = availableList.stream()
                .map(AudioAnalysis::getFillerWordCount)
                .filter(Objects::nonNull)
                .mapToInt(Integer::intValue)
                .sum();
        int totalLongPauses = availableList.stream()
                .map(AudioAnalysis::getLongPauseCount)
                .filter(Objects::nonNull)
                .mapToInt(Integer::intValue)
                .sum();

        summary.put("averageWpm", wpms.isEmpty() ? null : averageBigDecimals(wpms, 2));
        summary.put("totalFillerWords", totalFillers);
        summary.put("averageSilenceRatio", silenceRatios.isEmpty() ? null : averageBigDecimals(silenceRatios, 4));
        summary.put("totalLongPauses", totalLongPauses);
        return summary;
    }

    private InsightsResult generateInsightsWithFallback(
            InterviewSession session,
            InterviewConfig config,
            String positionName,
            List<SessionQuestion> questions,
            Map<Long, Answer> answerByQuestionId,
            Map<Long, AudioAnalysis> audioByAnswerId,
            Map<Long, Evaluation> evalByAnswerId,
            BigDecimal mainQuestionAverageScore,
            List<TopicBreakdownItemDto> topicBreakdown,
            Map<String, Object> deliverySummary
    ) {
        List<Map<String, Object>> evaluatedAnswers = buildEvaluatedAnswerSummaries(
                session, questions, answerByQuestionId, audioByAnswerId, evalByAnswerId
        );

        if (evaluatedAnswers.isEmpty()) {
            return buildDeterministicFallbackInsights(
                    mainQuestionAverageScore,
                    evalByAnswerId.values(),
                    topicBreakdown,
                    deliverySummary
            );
        }

        Map<String, Object> payload = new LinkedHashMap<>();
        payload.put("session_mode", session.getSessionMode() != null ? session.getSessionMode().toUpperCase(Locale.ROOT) : "STANDARD");
        if (positionName != null && !positionName.isBlank()) {
            payload.put("position", positionName);
        }
        if (config != null && config.getLevel() != null && !config.getLevel().isBlank()) {
            payload.put("target_level", config.getLevel().toUpperCase(Locale.ROOT));
        }
        payload.put("evaluated_answers", evaluatedAnswers);

        try {
            Map<String, Object> envelope = fastApiClient.generateReportInsights(payload);
            Map<String, Object> data = fastApiClient.extractData(envelope);
            return parseAiInsights(data, mainQuestionAverageScore, evalByAnswerId.values(), topicBreakdown, deliverySummary);
        } catch (AppException ex) {
            log.warn("AI report insights failed for sessionId={}, using deterministic fallback: {}",
                    session.getId(), ex.getMessage());
            return buildDeterministicFallbackInsights(
                    mainQuestionAverageScore,
                    evalByAnswerId.values(),
                    topicBreakdown,
                    deliverySummary
            );
        } catch (Exception ex) {
            log.warn("Unexpected error generating AI report insights for sessionId={}, using deterministic fallback: {}",
                    session.getId(), ex.getMessage());
            return buildDeterministicFallbackInsights(
                    mainQuestionAverageScore,
                    evalByAnswerId.values(),
                    topicBreakdown,
                    deliverySummary
            );
        }
    }

    private List<Map<String, Object>> buildEvaluatedAnswerSummaries(
            InterviewSession session,
            List<SessionQuestion> questions,
            Map<Long, Answer> answerByQuestionId,
            Map<Long, AudioAnalysis> audioByAnswerId,
            Map<Long, Evaluation> evalByAnswerId
    ) {
        boolean isCustom = "CUSTOM".equalsIgnoreCase(session.getSessionMode());
        List<Map<String, Object>> list = new ArrayList<>();

        for (SessionQuestion sq : questions) {
            Answer answer = answerByQuestionId.get(sq.getId());
            if (answer == null) {
                continue;
            }
            Evaluation eval = evalByAnswerId.get(answer.getId());
            if (eval == null) {
                continue;
            }

            Map<String, Object> snapshot = parseJsonMap(sq.getQuestionSnapshot());
            Map<String, Object> item = new LinkedHashMap<>();
            item.put("question_id", isCustom || sq.getQuestionId() == null ? null : String.valueOf(sq.getQuestionId()));
            item.put("question_text", sq.getQuestionText());
            item.put("question_type", firstNonBlank(asString(snapshot.get("question_type")), asString(snapshot.get("questionType")), "TECHNICAL"));
            item.put("topic", firstNonBlank(asString(snapshot.get("topic_name")), asString(snapshot.get("topicName"))));
            item.put("is_follow_up", Boolean.TRUE.equals(eval.getIsFollowUp()));
            item.put("gate_decision", eval.getGateDecision() != null ? eval.getGateDecision() : "ANSWER");

            Map<String, Object> contentEval = new LinkedHashMap<>();
            contentEval.put("content_score", zeroIfNull(eval.getContentScore()));
            contentEval.put("relevance_score", zeroIfNull(eval.getRelevanceScore()));
            contentEval.put("keyword_score", zeroIfNull(eval.getKeywordScore()));
            contentEval.put("completeness_score", zeroIfNull(eval.getCompletenessScore()));
            contentEval.put("final_score", zeroIfNull(eval.getFinalScore()));
            contentEval.put("criteria_scores", parseMapList(eval.getCriteriaScoresJson()));
            contentEval.put("concept_checks", parseMapList(eval.getConceptChecksJson()));
            contentEval.put("evidence", parseStringList(eval.getEvidenceJson()));
            contentEval.put("strengths", parseStringList(eval.getStrengthsJson()));
            contentEval.put("improvements", parseStringList(eval.getImprovementsJson()));
            contentEval.put("semantic_relevance_score", eval.getSemanticRelevanceScore());
            contentEval.put("semantic_relevance_signal", eval.getSemanticRelevanceSignal() != null ? eval.getSemanticRelevanceSignal() : "UNAVAILABLE");
            contentEval.put("is_follow_up", Boolean.TRUE.equals(eval.getIsFollowUp()));
            contentEval.put("include_in_main_average", Boolean.TRUE.equals(eval.getIncludeInMainAverage()));
            item.put("content_evaluation", contentEval);

            AudioAnalysis audio = audioByAnswerId.get(answer.getId());
            if (audio != null) {
                Map<String, Object> delivery = new LinkedHashMap<>();
                delivery.put("available", Boolean.TRUE.equals(audio.getAvailable()));
                delivery.put("wpm", audio.getSpeakingRateWpm());
                delivery.put("audio_duration_sec", audio.getAudioDurationSec());
                delivery.put("speech_duration_sec", audio.getSpeechDurationSec());
                delivery.put("silence_ratio", audio.getSilenceRatio());
                delivery.put("long_pause_count", audio.getLongPauseCount());
                delivery.put("long_pause_duration_sec", audio.getLongPauseDurationSec());
                delivery.put("filler_word_count", audio.getFillerWordCount());
                delivery.put("filler_word_ratio", audio.getFillerWordRatio());
                delivery.put("pitch_mean_hz", audio.getPitchMeanHz());
                delivery.put("pitch_std_hz", audio.getPitchStdHz());
                delivery.put("rms_mean", audio.getRmsMean());
                delivery.put("rms_std", audio.getRmsStd());
                delivery.put("observations", parseStringList(audio.getObservationsJson()));
                item.put("delivery_metrics", delivery);
            }

            Map<String, Object> commMap = parseJsonMap(eval.getCommunicationFeedbackJson());
            if (!commMap.isEmpty()) {
                Map<String, Object> comm = new LinkedHashMap<>();
                comm.put("structure_feedback", firstNonBlank(asString(commMap.get("structure_feedback")), asString(commMap.get("structureFeedback")), ""));
                comm.put("coherence_feedback", firstNonBlank(asString(commMap.get("coherence_feedback")), asString(commMap.get("coherenceFeedback")), ""));
                comm.put("professional_tone_feedback", firstNonBlank(asString(commMap.get("professional_tone_feedback")), asString(commMap.get("professionalToneFeedback")), ""));
                comm.put("evidence", asStringList(commMap.get("evidence")));
                item.put("communication_feedback", comm);
            }

            list.add(item);
        }

        return list;
    }

    private InsightsResult parseAiInsights(
            Map<String, Object> data,
            BigDecimal mainQuestionAverageScore,
            Collection<Evaluation> evaluations,
            List<TopicBreakdownItemDto> topicBreakdown,
            Map<String, Object> deliverySummary
    ) {
        InsightsResult fallback = buildDeterministicFallbackInsights(
                mainQuestionAverageScore, evaluations, topicBreakdown, deliverySummary
        );
        if (data == null || data.isEmpty()) {
            return fallback;
        }

        String overallSummary = firstNonBlank(
                asString(data.get("overall_summary")),
                asString(data.get("overallSummary")),
                fallback.overallFeedback()
        );
        List<String> strengths = asStringList(data.get("strengths"));
        if (strengths.isEmpty()) {
            strengths = fallback.strengths();
        }
        List<String> weaknesses = asStringList(data.get("weaknesses"));
        if (weaknesses.isEmpty()) {
            weaknesses = fallback.weaknesses();
        }

        List<String> recommendations = extractRecommendationsFromAi(data);
        if (recommendations.isEmpty()) {
            recommendations = fallback.recommendations();
        }

        String deliverySummaryText = firstNonBlank(
                asString(data.get("delivery_summary")),
                asString(data.get("deliverySummary")),
                fallback.deliverySummaryText()
        );
        String communicationSummary = firstNonBlank(
                asString(data.get("communication_summary")),
                asString(data.get("communicationSummary")),
                fallback.communicationSummary()
        );

        Map<String, Object> meta = asMap(data.get("meta"));
        String modelVersion = meta != null ? asString(meta.get("model_version")) : null;
        String pipelineVersion = meta != null ? asString(meta.get("pipeline_version")) : null;
        String promptVersion = meta != null ? asString(meta.get("prompt_version")) : null;

        return new InsightsResult(
                overallSummary,
                strengths,
                weaknesses,
                recommendations,
                deliverySummaryText,
                communicationSummary,
                modelVersion,
                pipelineVersion,
                promptVersion
        );
    }

    private List<String> extractRecommendationsFromAi(Map<String, Object> data) {
        List<String> direct = asStringList(data.get("recommendations"));
        if (!direct.isEmpty()) {
            return direct;
        }
        Object roadmapObj = data.get("study_roadmap");
        if (roadmapObj == null) {
            roadmapObj = data.get("studyRoadmap");
        }
        if (!(roadmapObj instanceof List<?> roadmapList)) {
            return List.of();
        }

        List<String> result = new ArrayList<>();
        for (Object item : roadmapList) {
            if (item instanceof String s && !s.isBlank()) {
                result.add(s.trim());
            } else if (item instanceof Map<?, ?> rawMap) {
                @SuppressWarnings("unchecked")
                Map<String, Object> map = (Map<String, Object>) rawMap;
                String topic = firstNonBlank(asString(map.get("topic_or_concept")), asString(map.get("topicOrConcept")));
                String priority = asString(map.get("priority"));
                String reason = asString(map.get("reason"));
                List<String> actions = asStringList(map.get("recommended_actions"));
                if (actions.isEmpty()) {
                    actions = asStringList(map.get("recommendedActions"));
                }

                StringBuilder sb = new StringBuilder();
                if (priority != null && !priority.isBlank()) {
                    sb.append("[").append(priority.trim().toUpperCase(Locale.ROOT)).append("] ");
                }
                if (topic != null && !topic.isBlank()) {
                    sb.append(topic.trim());
                }
                if (reason != null && !reason.isBlank()) {
                    if (!sb.isEmpty()) {
                        sb.append(": ");
                    }
                    sb.append(reason.trim());
                }
                if (!actions.isEmpty()) {
                    if (!sb.isEmpty()) {
                        sb.append(" — Hành động gợi ý: ");
                    }
                    sb.append(String.join("; ", actions));
                }
                if (!sb.isEmpty()) {
                    result.add(sb.toString());
                }
            }
        }
        return result;
    }

    private InsightsResult buildDeterministicFallbackInsights(
            BigDecimal mainAverage,
            Collection<Evaluation> evaluations,
            List<TopicBreakdownItemDto> topicBreakdown,
            Map<String, Object> deliverySummary
    ) {
        Set<String> strengths = new LinkedHashSet<>();
        Set<String> weaknesses = new LinkedHashSet<>();

        for (Evaluation eval : evaluations) {
            for (String s : parseStringList(eval.getStrengthsJson())) {
                if (strengths.size() < 5) {
                    strengths.add(s);
                }
            }
            for (String imp : parseStringList(eval.getImprovementsJson())) {
                if (weaknesses.size() < 5) {
                    weaknesses.add(imp);
                }
            }
        }

        if (strengths.isEmpty()) {
            if (mainAverage.compareTo(BigDecimal.valueOf(75)) >= 0) {
                strengths.add("Nắm vững kiến thức nền tảng và trình bày câu trả lời đúng trọng tâm câu hỏi.");
            } else if (mainAverage.compareTo(BigDecimal.valueOf(50)) >= 0) {
                strengths.add("Đã thể hiện được tư duy cơ bản và chạm tới một số ý chính trong các câu hỏi.");
            } else {
                strengths.add("Hoàn thành phiên luyện tập và đã ghi nhận dữ liệu chi tiết để xây dựng lộ trình cải thiện.");
            }
        }

        if (weaknesses.isEmpty()) {
            if (mainAverage.compareTo(BigDecimal.valueOf(80)) < 0) {
                weaknesses.add("Cần bổ sung thêm ví dụ thực tế, phân tích trade-off và các khái niệm chuyên sâu còn thiếu.");
            } else {
                weaknesses.add("Có thể mở rộng thêm các edge-case và số liệu thực tế để câu trả lời thuyết phục hơn nữa.");
            }
        }

        List<String> recommendations = new ArrayList<>();
        List<TopicBreakdownItemDto> weakestTopics = topicBreakdown.stream()
                .sorted(Comparator.comparing(TopicBreakdownItemDto::averageScore))
                .limit(3)
                .toList();
        for (TopicBreakdownItemDto topic : weakestTopics) {
            recommendations.add(String.format(
                    Locale.ROOT,
                    "Ôn tập trọng tâm chủ đề %s (điểm trung bình %.2f/100): hệ thống lại các khái niệm cốt lõi và luyện trả lời kèm ví dụ thực tế.",
                    topic.topicName(),
                    topic.averageScore().doubleValue()
            ));
        }
        if (recommendations.isEmpty()) {
            recommendations.add("Luyện tập trả lời theo cấu trúc rõ ràng (Mở ý -> Giải thích cơ chế -> Ví dụ/Trade-off -> Kết luận).");
            recommendations.add("Thực hiện lại phiên phỏng vấn sau khi ôn tập các điểm cần cải thiện để theo dõi sự tiến bộ.");
        }

        String levelBand;
        if (mainAverage.compareTo(BigDecimal.valueOf(80)) >= 0) {
            levelBand = "tốt";
        } else if (mainAverage.compareTo(BigDecimal.valueOf(60)) >= 0) {
            levelBand = "khá";
        } else if (mainAverage.compareTo(BigDecimal.valueOf(40)) >= 0) {
            levelBand = "trung bình";
        } else {
            levelBand = "cần cải thiện nhiều";
        }

        String overallFeedback = String.format(
                Locale.ROOT,
                "Bạn đã hoàn thành phiên phỏng vấn với điểm trung bình câu chính đạt %.2f/100 (mức %s). "
                        + "Hãy xem chi tiết từng câu hỏi bên dưới để củng cố các khái niệm còn thiếu và tối ưu cách trình bày.",
                mainAverage.doubleValue(),
                levelBand
        );

        String deliverySummaryText = Boolean.TRUE.equals(deliverySummary.get("available"))
                ? "Các chỉ số trình bày âm thanh (tốc độ nói, từ đệm, khoảng lặng) đã được tổng hợp từ bản ghi của bạn."
                : "Chưa có dữ liệu phân tích âm thanh cho phiên phỏng vấn này.";

        String communicationSummary = "Duy trì cách trình bày có cấu trúc, liên kết ý mạch lạc và sử dụng ngôn ngữ chuyên nghiệp khi trả lời.";

        return new InsightsResult(
                overallFeedback,
                new ArrayList<>(strengths),
                new ArrayList<>(weaknesses),
                recommendations,
                deliverySummaryText,
                communicationSummary,
                "deterministic-fallback",
                "report-fallback-v1",
                "none"
        );
    }

    private SessionReport persistReportInTransaction(
            Long sessionId,
            BigDecimal mainQuestionAverageScore,
            int totalQuestionsAnswered,
            List<TopicBreakdownItemDto> topicBreakdown,
            Map<String, Object> deliverySummary,
            InsightsResult insights
    ) {
        SessionReport saved = transactionTemplate.execute(status -> {
            Optional<SessionReport> existing = sessionReportRepository.findBySessionId(sessionId);
            if (existing.isPresent()) {
                return existing.get();
            }

            SessionReport report = new SessionReport();
            report.setSessionId(sessionId);
            report.setMainQuestionAverageScore(mainQuestionAverageScore);
            report.setTotalQuestionsAnswered(totalQuestionsAnswered);
            report.setOverallFeedback(insights.overallFeedback());
            report.setStrengthsJson(toJsonQuietly(insights.strengths()));
            report.setWeaknessesJson(toJsonQuietly(insights.weaknesses()));
            report.setRecommendationsJson(toJsonQuietly(insights.recommendations()));
            report.setTopicBreakdownJson(toJsonQuietly(topicBreakdown));
            report.setDeliverySummaryJson(toJsonQuietly(deliverySummary));
            report.setCommunicationSummary(insights.communicationSummary());
            report.setModelVersion(insights.modelVersion());
            report.setPipelineVersion(insights.pipelineVersion());
            report.setPromptVersion(insights.promptVersion());
            report.setGeneratedAt(LocalDateTime.now());
            return sessionReportRepository.save(report);
        });

        if (saved == null) {
            SessionReport fallback = new SessionReport();
            fallback.setSessionId(sessionId);
            fallback.setMainQuestionAverageScore(mainQuestionAverageScore);
            fallback.setTotalQuestionsAnswered(totalQuestionsAnswered);
            fallback.setOverallFeedback(insights.overallFeedback());
            fallback.setStrengthsJson(toJsonQuietly(insights.strengths()));
            fallback.setWeaknessesJson(toJsonQuietly(insights.weaknesses()));
            fallback.setRecommendationsJson(toJsonQuietly(insights.recommendations()));
            fallback.setCommunicationSummary(insights.communicationSummary());
            fallback.setGeneratedAt(LocalDateTime.now());
            return fallback;
        }
        return saved;
    }

    private List<ReportQuestionItemDto> buildQuestionItems(
            List<SessionQuestion> questions,
            Map<Long, Answer> answerByQuestionId,
            Map<Long, Transcript> transcriptByAnswerId,
            Map<Long, AudioAnalysis> audioByAnswerId,
            Map<Long, Evaluation> evalByAnswerId
    ) {
        List<ReportQuestionItemDto> items = new ArrayList<>();

        for (SessionQuestion sq : questions) {
            Map<String, Object> snapshot = parseJsonMap(sq.getQuestionSnapshot());
            String topicName = firstNonBlank(asString(snapshot.get("topic_name")), asString(snapshot.get("topicName")));
            String difficulty = asString(snapshot.get("difficulty"));

            Answer answer = answerByQuestionId.get(sq.getId());
            Transcript transcript = answer != null ? transcriptByAnswerId.get(answer.getId()) : null;
            AudioAnalysis audioAnalysis = answer != null ? audioByAnswerId.get(answer.getId()) : null;
            Evaluation evaluation = answer != null ? evalByAnswerId.get(answer.getId()) : null;

            String transcriptText = resolveTranscriptText(answer, transcript);
            String audioUrl = answer != null && answer.getAudioPath() != null && !answer.getAudioPath().isBlank()
                    ? "/answers/" + answer.getId() + "/audio"
                    : null;

            boolean isFollowUp = evaluation != null
                    ? Boolean.TRUE.equals(evaluation.getIsFollowUp())
                    : Boolean.TRUE.equals(sq.getIsFollowUp());
            boolean includeInMainAverage = evaluation != null
                    ? Boolean.TRUE.equals(evaluation.getIncludeInMainAverage())
                    : Boolean.TRUE.equals(sq.getIncludeInMainAverage());

            items.add(new ReportQuestionItemDto(
                    sq.getId(),
                    sq.getQuestionId(),
                    sq.getSequenceNumber(),
                    sq.getQuestionText(),
                    topicName,
                    difficulty,
                    isFollowUp,
                    includeInMainAverage,
                    transcriptText,
                    audioUrl,
                    evaluation != null ? evaluation.getGateDecision() : null,
                    evaluation != null ? evaluation.getGateReason() : null,
                    evaluation != null ? toContentEvaluationDto(evaluation) : null,
                    audioAnalysis != null ? toDeliveryMetricsDto(audioAnalysis) : null,
                    evaluation != null ? toCommunicationFeedbackDto(evaluation.getCommunicationFeedbackJson()) : null
            ));
        }

        return items;
    }

    private ContentEvaluationDto toContentEvaluationDto(Evaluation eval) {
        return new ContentEvaluationDto(
                zeroIfNull(eval.getContentScore()),
                zeroIfNull(eval.getRelevanceScore()),
                zeroIfNull(eval.getKeywordScore()),
                zeroIfNull(eval.getCompletenessScore()),
                zeroIfNull(eval.getFinalScore()),
                parseCriteriaScores(eval.getCriteriaScoresJson()),
                parseConceptChecks(eval.getConceptChecksJson()),
                parseStringList(eval.getEvidenceJson()),
                parseStringList(eval.getStrengthsJson()),
                parseStringList(eval.getImprovementsJson()),
                eval.getSemanticRelevanceScore(),
                eval.getSemanticRelevanceSignal(),
                Boolean.TRUE.equals(eval.getIsFollowUp()),
                Boolean.TRUE.equals(eval.getIncludeInMainAverage())
        );
    }

    private DeliveryMetricsDto toDeliveryMetricsDto(AudioAnalysis audio) {
        return new DeliveryMetricsDto(
                Boolean.TRUE.equals(audio.getAvailable()),
                audio.getSpeakingRateWpm(),
                audio.getAudioDurationSec(),
                audio.getSpeechDurationSec(),
                audio.getSilenceRatio(),
                audio.getLongPauseCount(),
                audio.getLongPauseDurationSec(),
                audio.getFillerWordCount(),
                audio.getFillerWordRatio(),
                audio.getPitchMeanHz(),
                audio.getPitchStdHz(),
                audio.getRmsMean(),
                audio.getRmsStd(),
                parseStringList(audio.getObservationsJson())
        );
    }

    private CommunicationFeedbackDto toCommunicationFeedbackDto(String json) {
        Map<String, Object> map = parseJsonMap(json);
        if (map.isEmpty()) {
            return null;
        }
        return new CommunicationFeedbackDto(
                firstNonBlank(asString(map.get("structure_feedback")), asString(map.get("structureFeedback")), ""),
                firstNonBlank(asString(map.get("coherence_feedback")), asString(map.get("coherenceFeedback")), ""),
                firstNonBlank(asString(map.get("professional_tone_feedback")), asString(map.get("professionalToneFeedback")), ""),
                asStringList(map.get("evidence"))
        );
    }

    private List<CriterionScoreDto> parseCriteriaScores(String json) {
        List<Map<String, Object>> maps = parseMapList(json);
        if (maps.isEmpty()) {
            return List.of();
        }
        List<CriterionScoreDto> result = new ArrayList<>();
        for (Map<String, Object> m : maps) {
            result.add(new CriterionScoreDto(
                    firstNonBlank(asString(m.get("criterion_key")), asString(m.get("criterionKey")), ""),
                    firstNonBlank(asString(m.get("criterion_name")), asString(m.get("criterionName")), ""),
                    toInteger(m.get("score_0_4") != null ? m.get("score_0_4") : m.get("score0To4")),
                    toBigDecimal(m.get("score_0_100") != null ? m.get("score_0_100") : m.get("score0To100"), 2),
                    toBigDecimal(m.get("weight"), 4),
                    firstNonBlank(asString(m.get("justification")), "")
            ));
        }
        return result;
    }

    private List<ConceptCheckDto> parseConceptChecks(String json) {
        List<Map<String, Object>> maps = parseMapList(json);
        if (maps.isEmpty()) {
            return List.of();
        }
        List<ConceptCheckDto> result = new ArrayList<>();
        for (Map<String, Object> m : maps) {
            result.add(new ConceptCheckDto(
                    firstNonBlank(asString(m.get("concept")), ""),
                    firstNonBlank(asString(m.get("status")), "MISSING"),
                    firstNonBlank(asString(m.get("evidence")), "")
            ));
        }
        return result;
    }

    private List<TopicBreakdownItemDto> computeTopicMasteryAcrossSessions(List<InterviewSession> sessions) {
        List<SessionQuestion> allQuestions = new ArrayList<>();
        for (InterviewSession s : sessions) {
            allQuestions.addAll(sessionQuestionRepository.findBySessionIdOrderBySequenceNumberAsc(s.getId()));
        }
        if (allQuestions.isEmpty()) {
            return List.of();
        }
        List<Long> questionIds = allQuestions.stream().map(SessionQuestion::getId).toList();
        List<Answer> answers = answerRepository.findBySessionQuestionIdIn(questionIds);
        if (answers.isEmpty()) {
            return List.of();
        }
        Map<Long, Answer> answerByQuestionId = answers.stream()
                .collect(Collectors.toMap(Answer::getSessionQuestionId, Function.identity(), (a, b) -> a));
        List<Long> answerIds = answers.stream().map(Answer::getId).toList();
        Map<Long, Evaluation> evalByAnswerId = evaluationRepository.findByAnswerIdIn(answerIds).stream()
                .collect(Collectors.toMap(Evaluation::getAnswerId, Function.identity(), (a, b) -> a));

        return computeTopicBreakdown(allQuestions, answerByQuestionId, evalByAnswerId);
    }

    private int computePracticeStreakDays(List<InterviewSession> completedSessions) {
        if (completedSessions.isEmpty()) {
            return 0;
        }
        Set<LocalDate> practiceDates = completedSessions.stream()
                .map(this::effectiveTimestamp)
                .filter(Objects::nonNull)
                .map(LocalDateTime::toLocalDate)
                .collect(Collectors.toSet());

        if (practiceDates.isEmpty()) {
            return 0;
        }

        LocalDate today = LocalDate.now();
        LocalDate cursor;
        if (practiceDates.contains(today)) {
            cursor = today;
        } else if (practiceDates.contains(today.minusDays(1))) {
            cursor = today.minusDays(1);
        } else {
            return 0;
        }

        int streak = 0;
        while (practiceDates.contains(cursor)) {
            streak++;
            cursor = cursor.minusDays(1);
        }
        return streak;
    }

    private Map<Long, InterviewConfig> loadConfigsById(List<InterviewSession> sessions) {
        Set<Long> configIds = sessions.stream()
                .map(InterviewSession::getConfigId)
                .filter(Objects::nonNull)
                .collect(Collectors.toSet());
        if (configIds.isEmpty()) {
            return Collections.emptyMap();
        }
        Map<Long, InterviewConfig> result = new HashMap<>();
        for (InterviewConfig cfg : interviewConfigRepository.findAllById(configIds)) {
            result.put(cfg.getId(), cfg);
        }
        return result;
    }

    private Map<Long, Position> loadPositionsById(Collection<InterviewConfig> configs) {
        Set<Long> positionIds = new HashSet<>();
        for (InterviewConfig cfg : configs) {
            if (cfg != null && cfg.getPositionId() != null) {
                positionIds.add(cfg.getPositionId());
            }
        }
        if (positionIds.isEmpty()) {
            return Collections.emptyMap();
        }
        Map<Long, Position> result = new HashMap<>();
        for (Position pos : positionRepository.findAllById(positionIds)) {
            result.put(pos.getId(), pos);
        }
        return result;
    }

    private HistoryItemResponse toHistoryItem(
            InterviewSession session,
            InterviewConfig config,
            Map<Long, Position> positionById
    ) {
        String positionName = config != null && config.getPositionId() != null && positionById.containsKey(config.getPositionId())
                ? positionById.get(config.getPositionId()).getPositionName()
                : null;
        return new HistoryItemResponse(
                session.getId(),
                session.getSessionMode(),
                session.getTitle(),
                positionName,
                config != null ? config.getLevel() : "JUNIOR",
                config != null ? config.getDifficulty() : "MEDIUM",
                session.getStatus(),
                config != null ? config.getTotalQuestions() : 0,
                session.getTotalScore(),
                session.getStartedAt(),
                session.getEndedAt(),
                session.getCreatedAt()
        );
    }

    private Long computeDurationSeconds(InterviewSession session, List<Answer> answers) {
        if (session.getStartedAt() != null && session.getEndedAt() != null) {
            long seconds = Duration.between(session.getStartedAt(), session.getEndedAt()).getSeconds();
            return Math.max(seconds, 0L);
        }
        BigDecimal totalAnswerSec = answers.stream()
                .map(Answer::getDurationSec)
                .filter(Objects::nonNull)
                .reduce(BigDecimal.ZERO, BigDecimal::add);
        if (totalAnswerSec.compareTo(BigDecimal.ZERO) > 0) {
            return totalAnswerSec.setScale(0, RoundingMode.HALF_UP).longValue();
        }
        return null;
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
        return null;
    }

    private LocalDateTime effectiveTimestamp(InterviewSession session) {
        if (session.getEndedAt() != null) {
            return session.getEndedAt();
        }
        return session.getCreatedAt();
    }

    private List<DashboardSummaryResponse.SkillBar> defaultSkillBars() {
        return List.of(
                new DashboardSummaryResponse.SkillBar("Content", ZERO_SCORE),
                new DashboardSummaryResponse.SkillBar("Relevance", ZERO_SCORE),
                new DashboardSummaryResponse.SkillBar("Keyword Coverage", ZERO_SCORE),
                new DashboardSummaryResponse.SkillBar("Completeness", ZERO_SCORE)
        );
    }

    private String buildRecommendedTopicReason(TopicBreakdownItemDto topic) {
        return String.format(
                Locale.ROOT,
                "Điểm trung bình %.2f/100 qua %d câu hỏi — nên ưu tiên ôn tập và thực hành thêm.",
                topic.averageScore().doubleValue(),
                topic.questionCount()
        );
    }

    private BigDecimal averageNonNull(List<Evaluation> evaluations, Function<Evaluation, BigDecimal> extractor) {
        List<BigDecimal> values = evaluations.stream()
                .map(extractor)
                .filter(Objects::nonNull)
                .toList();
        return averageBigDecimals(values, 2);
    }

    private BigDecimal averageBigDecimals(List<BigDecimal> values, int scale) {
        if (values == null || values.isEmpty()) {
            return BigDecimal.ZERO.setScale(scale, RoundingMode.HALF_UP);
        }
        BigDecimal sum = values.stream().reduce(BigDecimal.ZERO, BigDecimal::add);
        return sum.divide(BigDecimal.valueOf(values.size()), scale, RoundingMode.HALF_UP);
    }

    private BigDecimal zeroIfNull(BigDecimal value) {
        return value != null ? value.setScale(2, RoundingMode.HALF_UP) : ZERO_SCORE;
    }

    private Map<String, Object> parseJsonMap(String json) {
        if (json == null || json.isBlank()) {
            return Collections.emptyMap();
        }
        try {
            Map<String, Object> parsed = objectMapper.readValue(json, MAP_TYPE);
            return parsed != null ? parsed : Collections.emptyMap();
        } catch (JacksonException ex) {
            log.warn("Failed to parse JSON map: {}", ex.getMessage());
            return Collections.emptyMap();
        }
    }

    private List<Map<String, Object>> parseMapList(String json) {
        if (json == null || json.isBlank()) {
            return List.of();
        }
        try {
            List<Map<String, Object>> parsed = objectMapper.readValue(json, MAP_LIST_TYPE);
            return parsed != null ? parsed : List.of();
        } catch (JacksonException ex) {
            log.warn("Failed to parse JSON map list: {}", ex.getMessage());
            return List.of();
        }
    }

    private List<String> parseStringList(String json) {
        if (json == null || json.isBlank()) {
            return List.of();
        }
        try {
            List<String> parsed = objectMapper.readValue(json, STRING_LIST_TYPE);
            return parsed != null ? parsed : List.of();
        } catch (JacksonException ex) {
            log.warn("Failed to parse JSON string list: {}", ex.getMessage());
            return List.of();
        }
    }

    private String toJsonQuietly(Object value) {
        if (value == null) {
            return null;
        }
        try {
            return objectMapper.writeValueAsString(value);
        } catch (JacksonException ex) {
            log.warn("Failed to serialize JSON: {}", ex.getMessage());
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

    private List<String> asStringList(Object value) {
        if (!(value instanceof List<?> list)) {
            return List.of();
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

    private Integer toInteger(Object value) {
        if (value == null) {
            return null;
        }
        if (value instanceof Number n) {
            return n.intValue();
        }
        try {
            return Integer.parseInt(value.toString().trim());
        } catch (NumberFormatException ex) {
            return null;
        }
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

    private record InsightsResult(
            String overallFeedback,
            List<String> strengths,
            List<String> weaknesses,
            List<String> recommendations,
            String deliverySummaryText,
            String communicationSummary,
            String modelVersion,
            String pipelineVersion,
            String promptVersion
    ) {
    }
}
