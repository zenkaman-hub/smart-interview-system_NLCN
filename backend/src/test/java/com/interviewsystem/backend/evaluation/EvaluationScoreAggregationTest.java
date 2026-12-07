package com.interviewsystem.backend.evaluation;

import com.interviewsystem.backend.aiintegration.FastApiClient;
import com.interviewsystem.backend.answer.entity.Answer;
import com.interviewsystem.backend.answer.repository.AnswerRepository;
import com.interviewsystem.backend.answer.repository.AudioAnalysisRepository;
import com.interviewsystem.backend.answer.repository.TranscriptRepository;
import com.interviewsystem.backend.common.security.UserPrincipal;
import com.interviewsystem.backend.evaluation.dto.SessionCompleteResponse;
import com.interviewsystem.backend.evaluation.dto.SessionStatusResponse;
import com.interviewsystem.backend.evaluation.entity.Evaluation;
import com.interviewsystem.backend.evaluation.repository.EvaluationRepository;
import com.interviewsystem.backend.evaluation.service.EvaluationAsyncRunner;
import com.interviewsystem.backend.evaluation.service.SessionEvaluationService;
import com.interviewsystem.backend.interview.entity.InterviewSession;
import com.interviewsystem.backend.interview.entity.SessionQuestion;
import com.interviewsystem.backend.interview.repository.InterviewSessionRepository;
import com.interviewsystem.backend.interview.repository.SessionQuestionRepository;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.transaction.TransactionStatus;
import org.springframework.transaction.support.TransactionTemplate;
import tools.jackson.databind.ObjectMapper;

import java.math.BigDecimal;
import java.util.List;
import java.util.Optional;
import java.util.function.Consumer;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.doAnswer;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class EvaluationScoreAggregationTest {

    @Mock
    private InterviewSessionRepository interviewSessionRepository;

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
    private FastApiClient fastApiClient;

    @Mock
    private TransactionTemplate transactionTemplate;

    @Mock
    private EvaluationAsyncRunner mockAsyncRunner;

    private EvaluationAsyncRunner realAsyncRunner;
    private SessionEvaluationService sessionEvaluationService;

    @BeforeEach
    void setUp() {
        realAsyncRunner = new EvaluationAsyncRunner(
                interviewSessionRepository,
                sessionQuestionRepository,
                answerRepository,
                transcriptRepository,
                audioAnalysisRepository,
                evaluationRepository,
                fastApiClient,
                new ObjectMapper(),
                transactionTemplate
        );

        sessionEvaluationService = new SessionEvaluationService(
                interviewSessionRepository,
                sessionQuestionRepository,
                answerRepository,
                evaluationRepository,
                mockAsyncRunner,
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
    void computeMainQuestionAverageScoreExcludesFollowUpAnswers() {
        Evaluation main1 = buildEvaluation(1L, "80.00", false, true);
        Evaluation main2 = buildEvaluation(2L, "90.00", false, true);
        Evaluation followUp = buildEvaluation(3L, "20.00", true, false);
        Evaluation followUpMisflagged = buildEvaluation(4L, "10.00", true, true);
        Evaluation excludedMain = buildEvaluation(5L, "30.00", false, false);

        BigDecimal average = realAsyncRunner.computeMainQuestionAverageScore(
                List.of(main1, main2, followUp, followUpMisflagged, excludedMain)
        );

        assertThat(average).isEqualByComparingTo(new BigDecimal("85.00"));
    }

    @Test
    void computeMainQuestionAverageScoreReturnsZeroWhenOnlyFollowUpsExist() {
        Evaluation followUp = buildEvaluation(10L, "95.00", true, false);

        BigDecimal average = realAsyncRunner.computeMainQuestionAverageScore(List.of(followUp));

        assertThat(average).isEqualByComparingTo(new BigDecimal("0.00"));
    }

    @Test
    void completeSessionSetsStatusProcessingAndTriggersAsyncRunner() {
        InterviewSession session = new InterviewSession();
        session.setId(100L);
        session.setUserId(42L);
        session.setStatus("IN_PROGRESS");

        when(interviewSessionRepository.findById(100L)).thenReturn(Optional.of(session));
        when(interviewSessionRepository.save(any(InterviewSession.class))).thenAnswer(inv -> inv.getArgument(0));
        doAnswer(invocation -> {
            Consumer<TransactionStatus> callback = invocation.getArgument(0);
            callback.accept(mock(TransactionStatus.class));
            return null;
        }).when(transactionTemplate).executeWithoutResult(any());

        SessionCompleteResponse response = sessionEvaluationService.completeSession(100L);

        assertThat(response.sessionId()).isEqualTo(100L);
        assertThat(response.status()).isEqualTo("PROCESSING");
        assertThat(session.getStatus()).isEqualTo("PROCESSING");
        assertThat(session.getEndedAt()).isNotNull();
        verify(interviewSessionRepository).save(session);
        verify(mockAsyncRunner).evaluateSessionAsync(100L);
    }

    @Test
    void getSessionStatusCountsAnsweredAndEvaluatedQuestions() {
        InterviewSession session = new InterviewSession();
        session.setId(200L);
        session.setUserId(42L);
        session.setStatus("PROCESSING");

        SessionQuestion q1 = new SessionQuestion();
        q1.setId(11L);
        SessionQuestion q2 = new SessionQuestion();
        q2.setId(12L);

        Answer a1 = new Answer();
        a1.setId(101L);
        a1.setSessionQuestionId(11L);
        Answer a2 = new Answer();
        a2.setId(102L);
        a2.setSessionQuestionId(12L);

        Evaluation e1 = buildEvaluation(101L, "75.00", false, true);

        when(interviewSessionRepository.findById(200L)).thenReturn(Optional.of(session));
        when(sessionQuestionRepository.findBySessionIdOrderBySequenceNumberAsc(200L)).thenReturn(List.of(q1, q2));
        when(answerRepository.findBySessionQuestionIdIn(List.of(11L, 12L))).thenReturn(List.of(a1, a2));
        when(evaluationRepository.findByAnswerIdIn(List.of(101L, 102L))).thenReturn(List.of(e1));

        SessionStatusResponse status = sessionEvaluationService.getSessionStatus(200L);

        assertThat(status.sessionId()).isEqualTo(200L);
        assertThat(status.status()).isEqualTo("PROCESSING");
        assertThat(status.evaluatedCount()).isEqualTo(1);
        assertThat(status.totalAnswered()).isEqualTo(2);
        assertThat(status.reportReady()).isFalse();
    }

    private Evaluation buildEvaluation(Long answerId, String finalScore, boolean isFollowUp, boolean includeInMainAverage) {
        Evaluation evaluation = new Evaluation();
        evaluation.setAnswerId(answerId);
        evaluation.setFinalScore(new BigDecimal(finalScore));
        evaluation.setIsFollowUp(isFollowUp);
        evaluation.setIncludeInMainAverage(includeInMainAverage);
        return evaluation;
    }
}
