package com.interviewsystem.backend.interview;

import com.interviewsystem.backend.aiintegration.FastApiClient;
import com.interviewsystem.backend.catalog.repository.InterviewTypeRepository;
import com.interviewsystem.backend.catalog.repository.PositionRepository;
import com.interviewsystem.backend.common.exception.AppException;
import com.interviewsystem.backend.common.exception.ErrorCode;
import com.interviewsystem.backend.common.security.UserPrincipal;
import com.interviewsystem.backend.cv.repository.CvRepository;
import com.interviewsystem.backend.interview.dto.CreateSessionRequest;
import com.interviewsystem.backend.interview.dto.CustomQuestionInput;
import com.interviewsystem.backend.interview.dto.InterviewSessionDetailResponse;
import com.interviewsystem.backend.interview.dto.SessionQuestionItemResponse;
import com.interviewsystem.backend.interview.entity.InterviewConfig;
import com.interviewsystem.backend.interview.entity.InterviewSession;
import com.interviewsystem.backend.interview.entity.SessionQuestion;
import com.interviewsystem.backend.interview.repository.InterviewConfigRepository;
import com.interviewsystem.backend.interview.repository.InterviewSessionRepository;
import com.interviewsystem.backend.interview.repository.SessionQuestionRepository;
import com.interviewsystem.backend.interview.repository.SessionTopicDistributionRepository;
import com.interviewsystem.backend.interview.service.InterviewSessionService;
import com.interviewsystem.backend.interview.service.InterviewSessionTxService;
import com.interviewsystem.backend.question.repository.QuestionRepository;
import com.interviewsystem.backend.selector.service.SelectorService;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.context.SecurityContextHolder;
import tools.jackson.databind.ObjectMapper;

import java.util.List;
import java.util.Optional;
import java.util.concurrent.atomic.AtomicLong;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class InterviewSessionServiceTest {

    private static final Long USER_ID = 7L;

    @Mock
    private SelectorService selectorService;

    @Mock
    private InterviewConfigRepository interviewConfigRepository;

    @Mock
    private InterviewSessionRepository interviewSessionRepository;

    @Mock
    private SessionTopicDistributionRepository sessionTopicDistributionRepository;

    @Mock
    private SessionQuestionRepository sessionQuestionRepository;

    @Mock
    private PositionRepository positionRepository;

    @Mock
    private InterviewTypeRepository interviewTypeRepository;

    @Mock
    private CvRepository cvRepository;

    @Mock
    private QuestionRepository questionRepository;

    @Mock
    private FastApiClient fastApiClient;

    private InterviewSessionService interviewSessionService;

    @BeforeEach
    void setUp() {
        UserPrincipal principal = new UserPrincipal(USER_ID, "candidate@example.com", "USER");
        SecurityContextHolder.getContext().setAuthentication(
                new UsernamePasswordAuthenticationToken(principal, null, principal.getAuthorities())
        );

        InterviewSessionTxService txService = new InterviewSessionTxService(
                interviewConfigRepository,
                interviewSessionRepository,
                sessionTopicDistributionRepository,
                sessionQuestionRepository,
                positionRepository,
                interviewTypeRepository,
                cvRepository,
                new ObjectMapper()
        );
        this.interviewSessionService = new InterviewSessionService(selectorService, txService);
    }

    @AfterEach
    void tearDown() {
        SecurityContextHolder.clearContext();
    }

    @Test
    void createCustomSession_shouldSetQuestionIdNullAndSourceTypeCustom_andNeverWriteQuestionBank() {
        when(interviewConfigRepository.save(any(InterviewConfig.class))).thenAnswer(inv -> {
            InterviewConfig cfg = inv.getArgument(0);
            cfg.setId(10L);
            return cfg;
        });
        when(interviewSessionRepository.save(any(InterviewSession.class))).thenAnswer(inv -> {
            InterviewSession s = inv.getArgument(0);
            s.setId(100L);
            return s;
        });
        AtomicLong sqIdGen = new AtomicLong(1000L);
        when(sessionQuestionRepository.save(any(SessionQuestion.class))).thenAnswer(inv -> {
            SessionQuestion sq = inv.getArgument(0);
            sq.setId(sqIdGen.incrementAndGet());
            return sq;
        });

        CreateSessionRequest request = new CreateSessionRequest(
                "CUSTOM",
                null,
                null,
                "MIDDLE",
                "MEDIUM",
                null,
                20,
                null,
                null,
                false,
                null,
                "My Custom Spring Practice",
                List.of(
                        new CustomQuestionInput(
                                "Explain how Spring transaction propagation works.",
                                "TECHNICAL",
                                "MEDIUM",
                                "Spring Boot",
                                List.of("REQUIRED", "REQUIRES_NEW"),
                                List.of("@Transactional", "proxy", "rollback"),
                                List.of("Accuracy", "Depth"),
                                "Cover REQUIRED vs REQUIRES_NEW and self-invocation caveat.",
                                List.of("What happens on self-invocation within the same bean?")
                        )
                )
        );

        InterviewSessionDetailResponse response = interviewSessionService.createSession(request);

        assertThat(response.sessionId()).isEqualTo(100L);
        assertThat(response.sessionMode()).isEqualTo("CUSTOM");
        assertThat(response.status()).isEqualTo("PENDING");
        assertThat(response.totalQuestions()).isEqualTo(1);
        assertThat(response.questions()).hasSize(1);

        ArgumentCaptor<SessionQuestion> sqCaptor = ArgumentCaptor.forClass(SessionQuestion.class);
        verify(sessionQuestionRepository).save(sqCaptor.capture());
        SessionQuestion saved = sqCaptor.getValue();
        assertThat(saved.getQuestionId()).isNull();
        assertThat(saved.getSourceType()).isEqualTo("CUSTOM");
        assertThat(saved.getIsFollowUp()).isFalse();
        assertThat(saved.getIncludeInMainAverage()).isTrue();
        assertThat(saved.getQuestionSnapshot()).contains("REQUIRED", "@Transactional", "Spring Boot");

        verify(questionRepository, never()).save(any());
        verifyNoInteractions(selectorService);
        verifyNoInteractions(fastApiClient);
    }

    @Test
    void createFollowUp_shouldSetIsFollowUpTrueAndIncludeInMainAverageFalse_andEnforceMaxOne() {
        InterviewSession session = new InterviewSession();
        session.setId(200L);
        session.setUserId(USER_ID);
        session.setConfigId(20L);
        session.setStatus("IN_PROGRESS");

        SessionQuestion parent = new SessionQuestion();
        parent.setId(501L);
        parent.setSessionId(200L);
        parent.setQuestionId(99L);
        parent.setIsFollowUp(false);
        parent.setIncludeInMainAverage(true);
        parent.setSequenceNumber(1);
        parent.setSourceType("QUESTION_BANK");
        parent.setQuestionText("What is database indexing?");
        parent.setQuestionSnapshot("""
                {
                  "topic_name": "SQL",
                  "difficulty": "MEDIUM",
                  "question_type": "TECHNICAL",
                  "core_concepts": ["B-Tree", "Write overhead"],
                  "expected_keywords": ["index", "lookup"],
                  "rubric_criteria": ["Accuracy"],
                  "follow_up_questions": ["When would an index hurt write performance?"]
                }
                """);

        when(interviewSessionRepository.findById(200L)).thenReturn(Optional.of(session));
        when(sessionQuestionRepository.findByIdAndSessionId(501L, 200L)).thenReturn(Optional.of(parent));
        when(sessionQuestionRepository.findByParentSessionQuestionId(501L)).thenReturn(List.of());
        when(sessionQuestionRepository.findBySessionIdOrderBySequenceNumberAsc(200L)).thenReturn(List.of(parent));
        when(sessionQuestionRepository.save(any(SessionQuestion.class))).thenAnswer(inv -> {
            SessionQuestion sq = inv.getArgument(0);
            sq.setId(502L);
            return sq;
        });

        SessionQuestionItemResponse followUp = interviewSessionService.createFollowUp(200L, 501L);

        assertThat(followUp.sessionQuestionId()).isEqualTo(502L);
        assertThat(followUp.questionId()).isNull();
        assertThat(followUp.parentSessionQuestionId()).isEqualTo(501L);
        assertThat(followUp.isFollowUp()).isTrue();
        assertThat(followUp.includeInMainAverage()).isFalse();
        assertThat(followUp.sourceType()).isEqualTo("FOLLOW_UP");
        assertThat(followUp.sequenceNumber()).isEqualTo(2);
        assertThat(followUp.questionText()).isEqualTo("When would an index hurt write performance?");

        // Second follow-up for the same main question must be rejected
        SessionQuestion existingChild = new SessionQuestion();
        existingChild.setId(502L);
        existingChild.setParentSessionQuestionId(501L);
        when(sessionQuestionRepository.findByParentSessionQuestionId(501L)).thenReturn(List.of(existingChild));

        assertThatThrownBy(() -> interviewSessionService.createFollowUp(200L, 501L))
                .isInstanceOf(AppException.class)
                .satisfies(ex -> assertThat(((AppException) ex).getErrorCode())
                        .isEqualTo(ErrorCode.BUSINESS_RULE_VIOLATION));
    }

    @Test
    void startSession_shouldTransitionPendingToInProgressAndSetStartedAt() {
        InterviewSession session = new InterviewSession();
        session.setId(300L);
        session.setUserId(USER_ID);
        session.setConfigId(30L);
        session.setSessionMode("CUSTOM");
        session.setStatus("PENDING");

        InterviewConfig config = new InterviewConfig();
        config.setId(30L);
        config.setLevel("JUNIOR");
        config.setDifficulty("MEDIUM");
        config.setTotalQuestions(1);
        config.setDurationMinutes(15);

        when(interviewSessionRepository.findById(300L)).thenReturn(Optional.of(session));
        when(interviewSessionRepository.save(any(InterviewSession.class))).thenAnswer(inv -> inv.getArgument(0));
        when(interviewConfigRepository.findById(30L)).thenReturn(Optional.of(config));
        when(sessionQuestionRepository.findBySessionIdOrderBySequenceNumberAsc(300L)).thenReturn(List.of());

        InterviewSessionDetailResponse response = interviewSessionService.startSession(300L);

        assertThat(response.status()).isEqualTo("IN_PROGRESS");
        assertThat(response.startedAt()).isNotNull();
    }
}
