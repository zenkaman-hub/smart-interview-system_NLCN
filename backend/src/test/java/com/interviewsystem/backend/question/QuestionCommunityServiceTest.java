package com.interviewsystem.backend.question;

import com.interviewsystem.backend.common.exception.AppException;
import com.interviewsystem.backend.common.exception.ErrorCode;
import com.interviewsystem.backend.common.security.UserPrincipal;
import com.interviewsystem.backend.question.dto.CreateCommentRequest;
import com.interviewsystem.backend.question.dto.QuestionCommentResponse;
import com.interviewsystem.backend.question.dto.QuestionStarResponse;
import com.interviewsystem.backend.question.entity.Question;
import com.interviewsystem.backend.question.entity.QuestionComment;
import com.interviewsystem.backend.question.entity.QuestionStar;
import com.interviewsystem.backend.question.repository.QuestionCommentRepository;
import com.interviewsystem.backend.question.repository.QuestionRepository;
import com.interviewsystem.backend.question.repository.QuestionStarRepository;
import com.interviewsystem.backend.question.service.QuestionCommunityService;
import com.interviewsystem.backend.question.service.QuestionJsonHelper;
import com.interviewsystem.backend.user.entity.User;
import com.interviewsystem.backend.user.repository.UserRepository;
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

import java.util.Optional;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class QuestionCommunityServiceTest {

    @Mock
    private QuestionRepository questionRepository;

    @Mock
    private QuestionStarRepository questionStarRepository;

    @Mock
    private QuestionCommentRepository questionCommentRepository;

    @Mock
    private UserRepository userRepository;

    private QuestionCommunityService service;

    @BeforeEach
    void setUp() {
        QuestionJsonHelper jsonHelper = new QuestionJsonHelper(new ObjectMapper());
        service = new QuestionCommunityService(
                questionRepository,
                questionStarRepository,
                questionCommentRepository,
                userRepository,
                jsonHelper
        );
        authenticate(10L, "USER");
    }

    @AfterEach
    void tearDown() {
        SecurityContextHolder.clearContext();
    }

    @Test
    void toggleStarInsertsStarAndUpdatesCountWhenNotYetStarred() {
        Long questionId = 100L;
        Question question = buildQuestion(questionId, "APPROVED");

        when(questionRepository.findById(questionId)).thenReturn(Optional.of(question));
        when(questionStarRepository.findByQuestionIdAndUserId(questionId, 10L)).thenReturn(Optional.empty());
        when(questionStarRepository.save(any(QuestionStar.class))).thenAnswer(inv -> inv.getArgument(0));
        when(questionStarRepository.countByQuestionId(questionId)).thenReturn(1L);
        when(questionRepository.save(any(Question.class))).thenAnswer(inv -> inv.getArgument(0));

        QuestionStarResponse response = service.toggleStar(questionId);

        assertThat(response.questionId()).isEqualTo(questionId);
        assertThat(response.starred()).isTrue();
        assertThat(response.starCount()).isEqualTo(1);

        ArgumentCaptor<QuestionStar> starCaptor = ArgumentCaptor.forClass(QuestionStar.class);
        verify(questionStarRepository).save(starCaptor.capture());
        assertThat(starCaptor.getValue().getQuestionId()).isEqualTo(questionId);
        assertThat(starCaptor.getValue().getUserId()).isEqualTo(10L);

        ArgumentCaptor<Question> questionCaptor = ArgumentCaptor.forClass(Question.class);
        verify(questionRepository).save(questionCaptor.capture());
        assertThat(questionCaptor.getValue().getStarCount()).isEqualTo(1);
    }

    @Test
    void toggleStarRemovesStarAndDecrementsCountWhenAlreadyStarred() {
        Long questionId = 100L;
        Question question = buildQuestion(questionId, "APPROVED");
        question.setStarCount(1);

        QuestionStar existing = new QuestionStar();
        existing.setId(5L);
        existing.setQuestionId(questionId);
        existing.setUserId(10L);

        when(questionRepository.findById(questionId)).thenReturn(Optional.of(question));
        when(questionStarRepository.findByQuestionIdAndUserId(questionId, 10L)).thenReturn(Optional.of(existing));
        when(questionStarRepository.countByQuestionId(questionId)).thenReturn(0L);
        when(questionRepository.save(any(Question.class))).thenAnswer(inv -> inv.getArgument(0));

        QuestionStarResponse response = service.toggleStar(questionId);

        assertThat(response.questionId()).isEqualTo(questionId);
        assertThat(response.starred()).isFalse();
        assertThat(response.starCount()).isEqualTo(0);

        verify(questionStarRepository).delete(existing);
        verify(questionStarRepository, never()).save(any());

        ArgumentCaptor<Question> questionCaptor = ArgumentCaptor.forClass(Question.class);
        verify(questionRepository).save(questionCaptor.capture());
        assertThat(questionCaptor.getValue().getStarCount()).isEqualTo(0);
    }

    @Test
    void toggleStarOnNonApprovedQuestionThrowsAppException() {
        Long questionId = 101L;
        Question pendingQuestion = buildQuestion(questionId, "PENDING_REVIEW");

        when(questionRepository.findById(questionId)).thenReturn(Optional.of(pendingQuestion));

        assertThatThrownBy(() -> service.toggleStar(questionId))
                .isInstanceOf(AppException.class)
                .extracting(ex -> ((AppException) ex).getErrorCode())
                .isEqualTo(ErrorCode.BUSINESS_RULE_VIOLATION);

        verify(questionStarRepository, never()).save(any());
        verify(questionStarRepository, never()).delete(any());
        verify(questionRepository, never()).save(any());
    }

    @Test
    void deleteCommentByNonOwnerThrowsForbidden() {
        Long questionId = 200L;
        Long commentId = 50L;
        QuestionComment comment = new QuestionComment();
        comment.setId(commentId);
        comment.setQuestionId(questionId);
        comment.setUserId(99L);
        comment.setContent("Helpful question!");

        when(questionCommentRepository.findById(commentId)).thenReturn(Optional.of(comment));

        assertThatThrownBy(() -> service.deleteComment(questionId, commentId))
                .isInstanceOf(AppException.class)
                .extracting(ex -> ((AppException) ex).getErrorCode())
                .isEqualTo(ErrorCode.FORBIDDEN);

        verify(questionCommentRepository, never()).delete(any());
    }

    @Test
    void deleteCommentByAdminSucceedsForAnotherUsersComment() {
        authenticate(1L, "ADMIN");
        Long questionId = 200L;
        Long commentId = 51L;
        QuestionComment comment = new QuestionComment();
        comment.setId(commentId);
        comment.setQuestionId(questionId);
        comment.setUserId(99L);
        comment.setContent("Spam comment");

        when(questionCommentRepository.findById(commentId)).thenReturn(Optional.of(comment));

        service.deleteComment(questionId, commentId);

        verify(questionCommentRepository).delete(comment);
    }

    @Test
    void addCommentPersistsAndResolvesAuthorName() {
        Long questionId = 300L;
        Question question = buildQuestion(questionId, "APPROVED");
        User author = new User();
        author.setId(10L);
        author.setFullName("Nguyen Van A");

        when(questionRepository.findById(questionId)).thenReturn(Optional.of(question));
        when(questionCommentRepository.save(any(QuestionComment.class))).thenAnswer(inv -> {
            QuestionComment c = inv.getArgument(0);
            c.setId(77L);
            return c;
        });
        when(userRepository.findById(10L)).thenReturn(Optional.of(author));

        QuestionCommentResponse response = service.addComment(questionId, new CreateCommentRequest("  Great explanation!  "));

        assertThat(response.id()).isEqualTo(77L);
        assertThat(response.questionId()).isEqualTo(questionId);
        assertThat(response.userId()).isEqualTo(10L);
        assertThat(response.authorName()).isEqualTo("Nguyen Van A");
        assertThat(response.content()).isEqualTo("Great explanation!");
        assertThat(response.canDelete()).isTrue();
    }

    private void authenticate(Long userId, String role) {
        UserPrincipal principal = new UserPrincipal(userId, "user" + userId + "@example.com", role);
        SecurityContextHolder.getContext().setAuthentication(
                new UsernamePasswordAuthenticationToken(principal, null, principal.getAuthorities())
        );
    }

    private Question buildQuestion(Long id, String status) {
        Question q = new Question();
        q.setId(id);
        q.setQuestionCode("QB_TEST_" + id);
        q.setQuestionText("Explain Java Memory Model");
        q.setQuestionType("TECHNICAL");
        q.setDifficulty("MEDIUM");
        q.setStatus(status);
        q.setStarCount(0);
        q.setUsageCount(0);
        return q;
    }
}
