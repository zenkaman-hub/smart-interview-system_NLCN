package com.interviewsystem.backend.report;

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
import com.interviewsystem.backend.common.exception.AppException;
import com.interviewsystem.backend.common.exception.ErrorCode;
import com.interviewsystem.backend.common.security.UserPrincipal;
import com.interviewsystem.backend.evaluation.entity.Evaluation;
import com.interviewsystem.backend.evaluation.repository.EvaluationRepository;
import com.interviewsystem.backend.interview.entity.InterviewConfig;
import com.interviewsystem.backend.interview.entity.InterviewSession;
import com.interviewsystem.backend.interview.entity.SessionQuestion;
import com.interviewsystem.backend.interview.repository.InterviewConfigRepository;
import com.interviewsystem.backend.interview.repository.InterviewSessionRepository;
import com.interviewsystem.backend.interview.repository.SessionQuestionRepository;
import com.interviewsystem.backend.report.dto.SessionReportResponse;
import com.interviewsystem.backend.report.entity.SessionReport;
import com.interviewsystem.backend.report.repository.SessionReportRepository;
import com.interviewsystem.backend.report.service.ReportService;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.transaction.TransactionStatus;
import org.springframework.transaction.support.TransactionCallback;
import org.springframework.transaction.support.TransactionTemplate;
import tools.jackson.databind.ObjectMapper;

import java.math.BigDecimal;
import java.time.LocalDateTime;
import java.util.List;
import java.util.Map;
import java.util.Optional;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyMap;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class ReportServiceTest {

    @Mock
    private SessionReportRepository sessionReportRepository;

    @Mock
    private InterviewSessionRepository interviewSessionRepository;

    @Mock
    private InterviewConfigRepository interviewConfigRepository;

    @Mock
    private SessionQuestionRepository sessionQuestionRepository;

    @Mock
    private AnswerRepository answerRepository;

    @Mock
    private TranscriptRepository transcriptRepository;

    @Mock
    private AudioAnalysisRepository audioAnalysisRepository;

    @Mock
    private EvaluationRepository evaluationRepository;

    @Mock
    private PositionRepository positionRepository;

    @Mock
    private InterviewTypeRepository interviewTypeRepository;

    @Mock
    private FastApiClient fastApiClient;

    @Mock
    private TransactionTemplate transactionTemplate;

    private ReportService reportService;

    @BeforeEach
    void setUp() {
        reportService = new ReportService(
                sessionReportRepository,
                interviewSessionRepository,
                interviewConfigRepository,
                sessionQuestionRepository,
                answerRepository,
                transcriptRepository,
                audioAnalysisRepository,
                evaluationRepository,
                positionRepository,
                interviewTypeRepository,
                fastApiClient,
                new ObjectMapper(),
                transactionTemplate
        );

        UserPrincipal principal = new UserPrincipal(42L, "candidate@example.com", "USER");
        SecurityContextHolder.getContext().setAuthentication(
                new UsernamePasswordAuthenticationToken(principal, null, principal.getAuthorities())
        );
    }

    @AfterEach
    void tearDown() {
        SecurityContextHolder.clearContext();
    }

    @Test
    void computeMainQuestionAverageScoreStrictlyExcludesFollowUps() {
        Evaluation main1 = buildEvaluation(1L, "80.00", false, true);
        Evaluation main2 = buildEvaluation(2L, "90.00", false, true);
        Evaluation followUp = buildEvaluation(3L, "20.00", true, false);
        Evaluation misflaggedFollowUp = buildEvaluation(4L, "10.00", true, true);
        Evaluation excludedMain = buildEvaluation(5L, "30.00", false, false);

        BigDecimal avg = reportService.computeMainQuestionAverageScore(
                List.of(main1, main2, followUp, misflaggedFollowUp, excludedMain)
        );

        assertThat(avg).isEqualByComparingTo(new BigDecimal("85.00"));
    }

    @Test
    void getSessionReportFallsBackCleanlyWhenAiServiceThrowsAppException() {
        Long sessionId = 100L;
        InterviewSession session = buildCompletedSession(sessionId, 42L, 10L);
        InterviewConfig config = buildConfig(10L, 1L, 2L);
        Position position = new Position();
        position.setId(1L);
        position.setPositionName("Backend Java Developer");
        InterviewType interviewType = new InterviewType();
        interviewType.setId(2L);
        interviewType.setTypeName("Technical");

        SessionQuestion mainQ1 = buildQuestion(1001L, sessionId, 1, false, true, "Spring Boot", "Explain IoC container");
        SessionQuestion mainQ2 = buildQuestion(1002L, sessionId, 2, false, true, "Database", "Explain B-Tree index");
        SessionQuestion followUpQ = buildQuestion(1003L, sessionId, 3, true, false, "Database", "Follow-up on covering index");

        Answer a1 = buildAnswer(2001L, 1001L, "audios/a1.webm", "Submitted text 1");
        Answer a2 = buildAnswer(2002L, 1002L, null, "Submitted text 2");
        Answer a3 = buildAnswer(2003L, 1003L, "audios/a3.webm", "Follow-up answer");

        Transcript t1 = new Transcript();
        t1.setAnswerId(2001L);
        t1.setRawText("Raw text 1");
        t1.setEditedText("Edited transcript 1");

        AudioAnalysis audio1 = new AudioAnalysis();
        audio1.setAnswerId(2001L);
        audio1.setAvailable(true);
        audio1.setSpeakingRateWpm(new BigDecimal("135.50"));
        audio1.setFillerWordCount(3);
        audio1.setSilenceRatio(new BigDecimal("0.1200"));
        audio1.setLongPauseCount(1);
        audio1.setObservationsJson("[\"Tốc độ nói ổn định\"]");

        Evaluation e1 = buildEvaluation(2001L, "82.00", false, true);
        e1.setStrengthsJson("[\"Giải thích rõ nguyên lý Dependency Injection\"]");
        e1.setImprovementsJson("[\"Cần bổ sung thêm ví dụ về Bean lifecycle\"]");
        e1.setCommunicationFeedbackJson("{\"structure_feedback\":\"Rõ ràng\",\"coherence_feedback\":\"Mạch lạc\",\"professional_tone_feedback\":\"Chuyên nghiệp\",\"evidence\":[\"Trích dẫn 1\"]}");

        Evaluation e2 = buildEvaluation(2002L, "68.00", false, true);
        e2.setStrengthsJson("[\"Nêu đúng cấu trúc cây cân bằng\"]");
        e2.setImprovementsJson("[\"Thiếu phân tích chi phí ghi khi có nhiều index\"]");

        Evaluation e3 = buildEvaluation(2003L, "30.00", true, false);

        when(interviewSessionRepository.findById(sessionId)).thenReturn(Optional.of(session));
        when(interviewConfigRepository.findById(10L)).thenReturn(Optional.of(config));
        when(positionRepository.findById(1L)).thenReturn(Optional.of(position));
        when(interviewTypeRepository.findById(2L)).thenReturn(Optional.of(interviewType));
        when(sessionQuestionRepository.findBySessionIdOrderBySequenceNumberAsc(sessionId))
                .thenReturn(List.of(mainQ1, mainQ2, followUpQ));
        when(answerRepository.findBySessionQuestionIdIn(List.of(1001L, 1002L, 1003L)))
                .thenReturn(List.of(a1, a2, a3));
        when(transcriptRepository.findByAnswerIdIn(List.of(2001L, 2002L, 2003L)))
                .thenReturn(List.of(t1));
        when(audioAnalysisRepository.findByAnswerIdIn(List.of(2001L, 2002L, 2003L)))
                .thenReturn(List.of(audio1));
        when(evaluationRepository.findByAnswerIdIn(List.of(2001L, 2002L, 2003L)))
                .thenReturn(List.of(e1, e2, e3));
        when(sessionReportRepository.findBySessionId(sessionId)).thenReturn(Optional.empty());
        when(fastApiClient.generateReportInsights(anyMap()))
                .thenThrow(new AppException(ErrorCode.AI_SERVICE_ERROR, "AI service offline"));

        stubTransactionExecute();
        when(sessionReportRepository.save(any(SessionReport.class))).thenAnswer(inv -> inv.getArgument(0));

        SessionReportResponse response = reportService.getSessionReport(sessionId);

        // Main average must be (82 + 68) / 2 = 75.00, excluding follow-up score 30.00
        assertThat(response.mainQuestionAverageScore()).isEqualByComparingTo(new BigDecimal("75.00"));
        assertThat(response.positionName()).isEqualTo("Backend Java Developer");
        assertThat(response.interviewTypeName()).isEqualTo("Technical");
        assertThat(response.totalQuestionsAnswered()).isEqualTo(3);
        assertThat(response.overallFeedback()).contains("75.00/100");
        assertThat(response.strengths()).contains("Giải thích rõ nguyên lý Dependency Injection");
        assertThat(response.weaknesses()).contains("Cần bổ sung thêm ví dụ về Bean lifecycle");
        assertThat(response.recommendations()).isNotEmpty();
        assertThat(response.topicBreakdown()).hasSize(2);
        assertThat(response.deliverySummary()).containsEntry("available", true);
        assertThat(response.deliverySummary()).containsEntry("totalFillerWords", 3);

        // Verify 3-block items, transcript preference, and audioUrl
        assertThat(response.items()).hasSize(3);
        assertThat(response.items().get(0).transcript()).isEqualTo("Edited transcript 1");
        assertThat(response.items().get(0).audioUrl()).isEqualTo("/answers/2001/audio");
        assertThat(response.items().get(0).contentEvaluation()).isNotNull();
        assertThat(response.items().get(0).deliveryMetrics()).isNotNull();
        assertThat(response.items().get(0).deliveryMetrics().available()).isTrue();
        assertThat(response.items().get(0).communicationFeedback()).isNotNull();
        assertThat(response.items().get(0).communicationFeedback().structureFeedback()).isEqualTo("Rõ ràng");
        assertThat(response.items().get(1).audioUrl()).isNull();
        assertThat(response.items().get(2).isFollowUp()).isTrue();
        assertThat(response.items().get(2).includeInMainAverage()).isFalse();

        ArgumentCaptor<SessionReport> savedCaptor = ArgumentCaptor.forClass(SessionReport.class);
        verify(sessionReportRepository).save(savedCaptor.capture());
        assertThat(savedCaptor.getValue().getMainQuestionAverageScore())
                .isEqualByComparingTo(new BigDecimal("75.00"));
    }

    @Test
    void getSessionReportNeverAllowsLlmToOverrideMainQuestionAverageScore() {
        Long sessionId = 101L;
        InterviewSession session = buildCompletedSession(sessionId, 42L, 11L);
        InterviewConfig config = buildConfig(11L, null, null);
        SessionQuestion mainQ = buildQuestion(1101L, sessionId, 1, false, true, "Java Core", "Explain HashMap");
        Answer answer = buildAnswer(2101L, 1101L, null, "HashMap uses array of buckets");
        Evaluation eval = buildEvaluation(2101L, "72.50", false, true);

        when(interviewSessionRepository.findById(sessionId)).thenReturn(Optional.of(session));
        when(interviewConfigRepository.findById(11L)).thenReturn(Optional.of(config));
        when(sessionQuestionRepository.findBySessionIdOrderBySequenceNumberAsc(sessionId)).thenReturn(List.of(mainQ));
        when(answerRepository.findBySessionQuestionIdIn(List.of(1101L))).thenReturn(List.of(answer));
        when(transcriptRepository.findByAnswerIdIn(List.of(2101L))).thenReturn(List.of());
        when(audioAnalysisRepository.findByAnswerIdIn(List.of(2101L))).thenReturn(List.of());
        when(evaluationRepository.findByAnswerIdIn(List.of(2101L))).thenReturn(List.of(eval));
        when(sessionReportRepository.findBySessionId(sessionId)).thenReturn(Optional.empty());

        Map<String, Object> aiData = Map.of(
                "main_question_average_score", 99.99,
                "overall_summary", "Ứng viên nắm khá tốt cấu trúc HashMap.",
                "strengths", List.of("Hiểu cơ chế bucket và hashCode"),
                "weaknesses", List.of("Chưa nhắc tới treeification từ Java 8"),
                "study_roadmap", List.of(Map.of(
                        "topic_or_concept", "Java Collections",
                        "priority", "HIGH",
                        "reason", "Cần bổ sung cơ chế xử lý collision",
                        "recommended_actions", List.of("Ôn tập Red-Black Tree trong HashMap")
                )),
                "communication_summary", "Trình bày rõ ràng."
        );
        when(fastApiClient.generateReportInsights(anyMap())).thenReturn(Map.of("data", aiData));
        when(fastApiClient.extractData(anyMap())).thenReturn(aiData);

        stubTransactionExecute();
        when(sessionReportRepository.save(any(SessionReport.class))).thenAnswer(inv -> inv.getArgument(0));

        SessionReportResponse response = reportService.getSessionReport(sessionId);

        assertThat(response.mainQuestionAverageScore()).isEqualByComparingTo(new BigDecimal("72.50"));
        assertThat(response.overallFeedback()).isEqualTo("Ứng viên nắm khá tốt cấu trúc HashMap.");
        assertThat(response.recommendations()).hasSize(1);
        assertThat(response.recommendations().get(0)).contains("[HIGH] Java Collections");
    }

    @SuppressWarnings("unchecked")
    private void stubTransactionExecute() {
        when(transactionTemplate.execute(any(TransactionCallback.class))).thenAnswer(invocation -> {
            TransactionCallback<Object> callback = invocation.getArgument(0);
            return callback.doInTransaction(mock(TransactionStatus.class));
        });
    }

    private InterviewSession buildCompletedSession(Long sessionId, Long userId, Long configId) {
        InterviewSession session = new InterviewSession();
        session.setId(sessionId);
        session.setUserId(userId);
        session.setConfigId(configId);
        session.setSessionMode("STANDARD");
        session.setTitle("Backend Mock Interview");
        session.setStatus("COMPLETED");
        session.setStartedAt(LocalDateTime.now().minusMinutes(15));
        session.setEndedAt(LocalDateTime.now());
        return session;
    }

    private InterviewConfig buildConfig(Long configId, Long positionId, Long interviewTypeId) {
        InterviewConfig config = new InterviewConfig();
        config.setId(configId);
        config.setPositionId(positionId);
        config.setInterviewTypeId(interviewTypeId);
        config.setLevel("JUNIOR");
        config.setDifficulty("MEDIUM");
        config.setTotalQuestions(2);
        return config;
    }

    private SessionQuestion buildQuestion(
            Long id,
            Long sessionId,
            int seq,
            boolean isFollowUp,
            boolean includeInMainAverage,
            String topicName,
            String text
    ) {
        SessionQuestion sq = new SessionQuestion();
        sq.setId(id);
        sq.setSessionId(sessionId);
        sq.setSequenceNumber(seq);
        sq.setIsFollowUp(isFollowUp);
        sq.setIncludeInMainAverage(includeInMainAverage);
        sq.setQuestionText(text);
        sq.setSourceType(isFollowUp ? "FOLLOW_UP" : "BANK");
        sq.setQuestionSnapshot("{\"topic_name\":\"" + topicName + "\",\"difficulty\":\"MEDIUM\",\"question_type\":\"TECHNICAL\"}");
        return sq;
    }

    private Answer buildAnswer(Long id, Long sessionQuestionId, String audioPath, String submittedText) {
        Answer answer = new Answer();
        answer.setId(id);
        answer.setSessionQuestionId(sessionQuestionId);
        answer.setAudioPath(audioPath);
        answer.setSubmittedText(submittedText);
        return answer;
    }

    private Evaluation buildEvaluation(Long answerId, String finalScore, boolean isFollowUp, boolean includeInMainAverage) {
        Evaluation eval = new Evaluation();
        eval.setAnswerId(answerId);
        eval.setGateDecision("ANSWER");
        eval.setContentScore(new BigDecimal(finalScore));
        eval.setRelevanceScore(new BigDecimal(finalScore));
        eval.setKeywordScore(new BigDecimal(finalScore));
        eval.setCompletenessScore(new BigDecimal(finalScore));
        eval.setFinalScore(new BigDecimal(finalScore));
        eval.setIsFollowUp(isFollowUp);
        eval.setIncludeInMainAverage(includeInMainAverage);
        return eval;
    }
}
