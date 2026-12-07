package com.interviewsystem.backend.question;

import com.interviewsystem.backend.aiintegration.FastApiClient;
import com.interviewsystem.backend.catalog.entity.Position;
import com.interviewsystem.backend.catalog.entity.Topic;
import com.interviewsystem.backend.common.exception.AppException;
import com.interviewsystem.backend.common.exception.ErrorCode;
import com.interviewsystem.backend.question.dto.QuestionResponse;
import com.interviewsystem.backend.question.dto.ReviewDecisionRequest;
import com.interviewsystem.backend.question.entity.Question;
import com.interviewsystem.backend.question.entity.QuestionModerationLog;
import com.interviewsystem.backend.question.repository.QuestionModerationLogRepository;
import com.interviewsystem.backend.question.repository.QuestionRepository;
import com.interviewsystem.backend.question.service.QuestionEmbeddingSyncService;
import com.interviewsystem.backend.question.service.QuestionJsonHelper;
import com.interviewsystem.backend.question.service.QuestionMapper;
import com.interviewsystem.backend.question.service.QuestionModerationService;
import com.interviewsystem.backend.question.service.QuestionModerationTxService;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import tools.jackson.databind.ObjectMapper;

import java.util.Map;
import java.util.Optional;
import java.util.Set;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyMap;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class QuestionModerationServiceTest {

    @Mock
    private QuestionRepository questionRepository;

    @Mock
    private QuestionModerationLogRepository moderationLogRepository;

    @Mock
    private FastApiClient fastApiClient;

    private QuestionModerationService moderationService;

    @BeforeEach
    void setUp() {
        QuestionJsonHelper jsonHelper = new QuestionJsonHelper(new ObjectMapper());
        QuestionMapper mapper = new QuestionMapper(jsonHelper);
        QuestionModerationTxService txService = new QuestionModerationTxService(
                questionRepository,
                moderationLogRepository,
                mapper
        );
        QuestionEmbeddingSyncService embeddingSyncService = new QuestionEmbeddingSyncService(fastApiClient);
        this.moderationService = new QuestionModerationService(txService, embeddingSyncService);
    }

    @Test
    void decide_shouldRejectSelfApproval_withSelfApprovalNotAllowedError() {
        Long contributorAndAdminId = 42L;
        Question question = buildPendingQuestion(100L, contributorAndAdminId);
        when(questionRepository.findById(100L)).thenReturn(Optional.of(question));

        ReviewDecisionRequest request = new ReviewDecisionRequest("APPROVED", "Looks good");

        assertThatThrownBy(() -> moderationService.decide(100L, contributorAndAdminId, request))
                .isInstanceOf(AppException.class)
                .satisfies(ex -> assertThat(((AppException) ex).getErrorCode())
                        .isEqualTo(ErrorCode.SELF_APPROVAL_NOT_ALLOWED));

        verify(questionRepository, never()).save(any());
        verify(moderationLogRepository, never()).save(any());
        verify(fastApiClient, never()).syncEmbeddingIndex(anyMap());
    }

    @Test
    void decide_shouldRequireNotesWhenRejecting() {
        Question question = buildPendingQuestion(101L, 10L);
        when(questionRepository.findById(101L)).thenReturn(Optional.of(question));

        ReviewDecisionRequest request = new ReviewDecisionRequest("REJECTED", "   ");

        assertThatThrownBy(() -> moderationService.decide(101L, 99L, request))
                .isInstanceOf(AppException.class)
                .satisfies(ex -> assertThat(((AppException) ex).getErrorCode())
                        .isEqualTo(ErrorCode.VALIDATION_ERROR));

        verify(questionRepository, never()).save(any());
        verify(moderationLogRepository, never()).save(any());
        verify(fastApiClient, never()).syncEmbeddingIndex(anyMap());
    }

    @Test
    void decide_shouldRequireNotesWhenRequestingChanges() {
        Question question = buildPendingQuestion(102L, 10L);
        when(questionRepository.findById(102L)).thenReturn(Optional.of(question));

        ReviewDecisionRequest request = new ReviewDecisionRequest("CHANGES_REQUESTED", null);

        assertThatThrownBy(() -> moderationService.decide(102L, 99L, request))
                .isInstanceOf(AppException.class)
                .satisfies(ex -> assertThat(((AppException) ex).getErrorCode())
                        .isEqualTo(ErrorCode.VALIDATION_ERROR));

        verify(questionRepository, never()).save(any());
        verify(moderationLogRepository, never()).save(any());
        verify(fastApiClient, never()).syncEmbeddingIndex(anyMap());
    }

    @Test
    void decide_shouldApproveAndLogAndSyncEmbeddingIndex_whenValidReviewer() {
        Long contributorId = 10L;
        Long reviewerId = 99L;
        Question question = buildPendingQuestion(103L, contributorId);
        when(questionRepository.findById(103L)).thenReturn(Optional.of(question));
        when(questionRepository.save(any(Question.class))).thenAnswer(inv -> inv.getArgument(0));
        when(fastApiClient.syncEmbeddingIndex(anyMap())).thenReturn(Map.of("success", true));

        ReviewDecisionRequest request = new ReviewDecisionRequest("APPROVED", "Verified rubric and keywords");

        QuestionResponse response = moderationService.decide(103L, reviewerId, request);

        assertThat(response.status()).isEqualTo("APPROVED");
        assertThat(response.approvedBy()).isEqualTo(reviewerId);
        assertThat(response.reviewNotes()).isEqualTo("Verified rubric and keywords");
        assertThat(response.reviewedAt()).isNotNull();

        ArgumentCaptor<QuestionModerationLog> logCaptor = ArgumentCaptor.forClass(QuestionModerationLog.class);
        verify(moderationLogRepository).save(logCaptor.capture());
        QuestionModerationLog savedLog = logCaptor.getValue();
        assertThat(savedLog.getReviewerId()).isEqualTo(reviewerId);
        assertThat(savedLog.getAction()).isEqualTo("APPROVED");
        assertThat(savedLog.getPreviousStatus()).isEqualTo("PENDING_REVIEW");
        assertThat(savedLog.getNewStatus()).isEqualTo("APPROVED");
        assertThat(savedLog.getNotes()).isEqualTo("Verified rubric and keywords");

        verify(fastApiClient).syncEmbeddingIndex(anyMap());
    }

    @Test
    void decide_shouldMoveToDraftWithoutSync_whenChangesRequestedWithNotes() {
        Question question = buildPendingQuestion(104L, 10L);
        when(questionRepository.findById(104L)).thenReturn(Optional.of(question));
        when(questionRepository.save(any(Question.class))).thenAnswer(inv -> inv.getArgument(0));

        ReviewDecisionRequest request = new ReviewDecisionRequest("CHANGES_REQUESTED", "Please clarify expected keywords");

        QuestionResponse response = moderationService.decide(104L, 99L, request);

        assertThat(response.status()).isEqualTo("DRAFT");
        assertThat(response.reviewNotes()).isEqualTo("Please clarify expected keywords");
        verify(moderationLogRepository).save(any(QuestionModerationLog.class));
        verify(fastApiClient, never()).syncEmbeddingIndex(anyMap());
    }

    private Question buildPendingQuestion(Long id, Long contributorId) {
        Position pos = new Position();
        pos.setId(1L);
        pos.setPositionCode("BACKEND_DEVELOPER");
        pos.setPositionName("Backend Developer");

        Topic topic = new Topic();
        topic.setId(2L);
        topic.setTopicCode("REST_API");
        topic.setTopicName("REST API");

        Question q = new Question();
        q.setId(id);
        q.setQuestionCode("COMM_1234ABCD");
        q.setQuestionText("Explain idempotency in REST API design.");
        q.setQuestionType("TECHNICAL");
        q.setDifficulty("MEDIUM");
        q.setSourceType("COMMUNITY");
        q.setStatus("PENDING_REVIEW");
        q.setContributorId(contributorId);
        q.setPositions(Set.of(pos));
        q.setTopics(Set.of(topic));
        return q;
    }
}
