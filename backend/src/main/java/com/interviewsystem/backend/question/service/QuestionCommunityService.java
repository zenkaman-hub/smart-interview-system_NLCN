package com.interviewsystem.backend.question.service;

import com.interviewsystem.backend.catalog.entity.Position;
import com.interviewsystem.backend.catalog.entity.Topic;
import com.interviewsystem.backend.common.dto.PageResponse;
import com.interviewsystem.backend.common.exception.AppException;
import com.interviewsystem.backend.common.exception.ErrorCode;
import com.interviewsystem.backend.common.security.SecurityUtils;
import com.interviewsystem.backend.common.security.UserPrincipal;
import com.interviewsystem.backend.question.dto.CreateCommentRequest;
import com.interviewsystem.backend.question.dto.QuestionBrowseResponse;
import com.interviewsystem.backend.question.dto.QuestionCommentResponse;
import com.interviewsystem.backend.question.dto.QuestionStarResponse;
import com.interviewsystem.backend.question.entity.Question;
import com.interviewsystem.backend.question.entity.QuestionComment;
import com.interviewsystem.backend.question.entity.QuestionStar;
import com.interviewsystem.backend.question.repository.QuestionCommentRepository;
import com.interviewsystem.backend.question.repository.QuestionRepository;
import com.interviewsystem.backend.question.repository.QuestionStarRepository;
import com.interviewsystem.backend.user.entity.User;
import com.interviewsystem.backend.user.repository.UserRepository;
import jakarta.persistence.criteria.Join;
import jakarta.persistence.criteria.JoinType;
import jakarta.persistence.criteria.Predicate;
import lombok.RequiredArgsConstructor;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Pageable;
import org.springframework.data.domain.Sort;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.stream.Collectors;

@Service
@RequiredArgsConstructor
public class QuestionCommunityService {

    private static final String APPROVED_STATUS = "APPROVED";

    private final QuestionRepository questionRepository;
    private final QuestionStarRepository questionStarRepository;
    private final QuestionCommentRepository questionCommentRepository;
    private final UserRepository userRepository;
    private final QuestionJsonHelper jsonHelper;

    @Transactional(readOnly = true)
    public PageResponse<QuestionBrowseResponse> browseQuestions(
            String q,
            Long positionId,
            Long topicId,
            String difficulty,
            String sort,
            int page,
            int size
    ) {
        int safePage = Math.max(page, 0);
        int safeSize = Math.min(Math.max(size, 1), 100);
        Pageable pageable = PageRequest.of(safePage, safeSize, resolveSort(sort));

        Specification<Question> spec = (root, query, cb) -> {
            if (query != null) {
                query.distinct(true);
            }
            List<Predicate> predicates = new ArrayList<>();
            predicates.add(cb.equal(cb.upper(root.get("status")), APPROVED_STATUS));

            if (difficulty != null && !difficulty.isBlank()) {
                predicates.add(cb.equal(cb.upper(root.get("difficulty")), difficulty.trim().toUpperCase(Locale.ROOT)));
            }
            if (positionId != null) {
                Join<Question, Position> posJoin = root.join("positions", JoinType.INNER);
                predicates.add(cb.equal(posJoin.get("id"), positionId));
            }
            if (topicId != null) {
                Join<Question, Topic> topicJoin = root.join("topics", JoinType.INNER);
                predicates.add(cb.equal(topicJoin.get("id"), topicId));
            }
            if (q != null && !q.isBlank()) {
                String pattern = "%" + q.trim().toLowerCase(Locale.ROOT) + "%";
                predicates.add(cb.or(
                        cb.like(cb.lower(root.get("questionText")), pattern),
                        cb.like(cb.lower(root.get("questionCode")), pattern)
                ));
            }
            return cb.and(predicates.toArray(new Predicate[0]));
        };

        Page<Question> questionPage = questionRepository.findAll(spec, pageable);
        List<Question> questions = questionPage.getContent();
        if (questions.isEmpty()) {
            return new PageResponse<>(
                    List.of(),
                    questionPage.getNumber(),
                    questionPage.getSize(),
                    questionPage.getTotalElements(),
                    questionPage.getTotalPages()
            );
        }

        List<Long> questionIds = questions.stream().map(Question::getId).toList();
        Long currentUserId = SecurityUtils.currentUserId();

        Set<Long> starredQuestionIds = questionStarRepository
                .findByUserIdAndQuestionIdIn(currentUserId, questionIds)
                .stream()
                .map(QuestionStar::getQuestionId)
                .collect(Collectors.toSet());

        Map<Long, Long> commentCountByQuestionId = questionCommentRepository
                .countByQuestionIdIn(questionIds)
                .stream()
                .collect(Collectors.toMap(
                        QuestionCommentRepository.QuestionCommentCount::getQuestionId,
                        QuestionCommentRepository.QuestionCommentCount::getCount,
                        (a, b) -> a
                ));

        List<QuestionBrowseResponse> items = questions.stream()
                .map(question -> toBrowseResponse(
                        question,
                        starredQuestionIds.contains(question.getId()),
                        commentCountByQuestionId.getOrDefault(question.getId(), 0L)
                ))
                .toList();

        return new PageResponse<>(
                items,
                questionPage.getNumber(),
                questionPage.getSize(),
                questionPage.getTotalElements(),
                questionPage.getTotalPages()
        );
    }

    @Transactional(readOnly = true)
    public QuestionBrowseResponse getQuestionDetail(Long questionId) {
        UserPrincipal currentUser = SecurityUtils.currentUser();
        Question question = findVisibleQuestion(questionId, currentUser);

        boolean starredByMe = questionStarRepository.existsByQuestionIdAndUserId(questionId, currentUser.userId());
        long commentCount = questionCommentRepository.countByQuestionId(questionId);

        return toBrowseResponse(question, starredByMe, commentCount);
    }

    @Transactional(readOnly = true)
    public QuestionStarResponse getStarStatus(Long questionId) {
        UserPrincipal currentUser = SecurityUtils.currentUser();
        Question question = findVisibleQuestion(questionId, currentUser);

        boolean starred = questionStarRepository.existsByQuestionIdAndUserId(questionId, currentUser.userId());
        return new QuestionStarResponse(
                question.getId(),
                starred,
                safeInt(question.getStarCount())
        );
    }

    @Transactional
    public QuestionStarResponse toggleStar(Long questionId) {
        Question question = questionRepository.findById(questionId)
                .orElseThrow(() -> new AppException(ErrorCode.RESOURCE_NOT_FOUND, "Question not found: " + questionId));
        if (!APPROVED_STATUS.equalsIgnoreCase(question.getStatus())) {
            throw new AppException(ErrorCode.BUSINESS_RULE_VIOLATION, "Only approved questions can be starred");
        }

        Long userId = SecurityUtils.currentUserId();
        Optional<QuestionStar> existing = questionStarRepository.findByQuestionIdAndUserId(questionId, userId);

        boolean starred;
        if (existing.isPresent()) {
            questionStarRepository.delete(existing.get());
            starred = false;
        } else {
            QuestionStar star = new QuestionStar();
            star.setQuestionId(questionId);
            star.setUserId(userId);
            questionStarRepository.save(star);
            starred = true;
        }

        int starCount = (int) questionStarRepository.countByQuestionId(questionId);
        question.setStarCount(starCount);
        questionRepository.save(question);

        return new QuestionStarResponse(questionId, starred, starCount);
    }

    @Transactional(readOnly = true)
    public List<QuestionCommentResponse> listComments(Long questionId) {
        UserPrincipal currentUser = SecurityUtils.currentUser();
        findVisibleQuestion(questionId, currentUser);

        List<QuestionComment> comments = questionCommentRepository.findByQuestionIdOrderByCreatedAtDesc(questionId);
        if (comments.isEmpty()) {
            return List.of();
        }

        Set<Long> userIds = comments.stream()
                .map(QuestionComment::getUserId)
                .collect(Collectors.toSet());
        Map<Long, String> authorNames = loadAuthorNames(userIds);

        return comments.stream()
                .map(comment -> toCommentResponse(comment, authorNames.get(comment.getUserId()), currentUser))
                .toList();
    }

    @Transactional
    public QuestionCommentResponse addComment(Long questionId, CreateCommentRequest request) {
        Question question = questionRepository.findById(questionId)
                .orElseThrow(() -> new AppException(ErrorCode.RESOURCE_NOT_FOUND, "Question not found: " + questionId));
        if (!APPROVED_STATUS.equalsIgnoreCase(question.getStatus())) {
            throw new AppException(ErrorCode.BUSINESS_RULE_VIOLATION, "Only approved questions can be commented on");
        }

        UserPrincipal currentUser = SecurityUtils.currentUser();
        QuestionComment comment = new QuestionComment();
        comment.setQuestionId(questionId);
        comment.setUserId(currentUser.userId());
        comment.setContent(request.content().trim());

        QuestionComment saved = questionCommentRepository.save(comment);
        String authorName = userRepository.findById(currentUser.userId())
                .map(User::getFullName)
                .filter(name -> name != null && !name.isBlank())
                .orElse("User #" + currentUser.userId());

        return toCommentResponse(saved, authorName, currentUser);
    }

    @Transactional
    public void deleteComment(Long questionId, Long commentId) {
        QuestionComment comment = questionCommentRepository.findById(commentId)
                .orElseThrow(() -> new AppException(ErrorCode.RESOURCE_NOT_FOUND, "Comment not found: " + commentId));
        if (!comment.getQuestionId().equals(questionId)) {
            throw new AppException(ErrorCode.RESOURCE_NOT_FOUND, "Comment not found for this question");
        }
        SecurityUtils.assertOwnerOrAdmin(comment.getUserId());
        questionCommentRepository.delete(comment);
    }

    private Question findVisibleQuestion(Long questionId, UserPrincipal currentUser) {
        Question question = questionRepository.findById(questionId)
                .orElseThrow(() -> new AppException(ErrorCode.RESOURCE_NOT_FOUND, "Question not found: " + questionId));
        if (!APPROVED_STATUS.equalsIgnoreCase(question.getStatus()) && !currentUser.isAdmin()) {
            throw new AppException(ErrorCode.RESOURCE_NOT_FOUND, "Question not found: " + questionId);
        }
        return question;
    }

    private Sort resolveSort(String sort) {
        if (sort == null || sort.isBlank()) {
            return Sort.by(Sort.Order.desc("createdAt"));
        }
        return switch (sort.trim().toLowerCase(Locale.ROOT)) {
            case "stars" -> Sort.by(
                    Sort.Order.desc("starCount"),
                    Sort.Order.desc("createdAt")
            );
            case "popular" -> Sort.by(
                    Sort.Order.desc("usageCount"),
                    Sort.Order.desc("starCount"),
                    Sort.Order.desc("createdAt")
            );
            case "newest" -> Sort.by(Sort.Order.desc("createdAt"));
            default -> Sort.by(Sort.Order.desc("createdAt"));
        };
    }

    private QuestionBrowseResponse toBrowseResponse(Question question, boolean starredByMe, long commentCount) {
        List<Position> sortedPositions = question.getPositions() == null
                ? Collections.emptyList()
                : question.getPositions().stream()
                .sorted(Comparator.comparing(Position::getPositionName, Comparator.nullsLast(Comparator.naturalOrder())))
                .toList();
        List<Topic> sortedTopics = question.getTopics() == null
                ? Collections.emptyList()
                : question.getTopics().stream()
                .sorted(Comparator.comparing(Topic::getTopicName, Comparator.nullsLast(Comparator.naturalOrder())))
                .toList();

        return new QuestionBrowseResponse(
                question.getId(),
                question.getQuestionCode(),
                question.getQuestionText(),
                question.getQuestionType(),
                question.getDifficulty(),
                jsonHelper.toStringList(question.getApplicableLevels()),
                question.getCognitiveLevel(),
                question.getIntent(),
                jsonHelper.toStringList(question.getCoreConcepts()),
                jsonHelper.toStringList(question.getExpectedKeywords()),
                question.getAnswerOutline(),
                sortedPositions.stream().map(Position::getId).toList(),
                sortedPositions.stream().map(Position::getPositionName).toList(),
                sortedTopics.stream().map(Topic::getId).toList(),
                sortedTopics.stream().map(Topic::getTopicName).toList(),
                safeInt(question.getUsageCount()),
                safeInt(question.getStarCount()),
                starredByMe,
                commentCount,
                question.getCreatedAt()
        );
    }

    private QuestionCommentResponse toCommentResponse(
            QuestionComment comment,
            String resolvedAuthorName,
            UserPrincipal currentUser
    ) {
        String authorName = (resolvedAuthorName != null && !resolvedAuthorName.isBlank())
                ? resolvedAuthorName
                : "User #" + comment.getUserId();
        boolean canDelete = currentUser.isAdmin() || currentUser.userId().equals(comment.getUserId());
        return new QuestionCommentResponse(
                comment.getId(),
                comment.getQuestionId(),
                comment.getUserId(),
                authorName,
                comment.getContent(),
                canDelete,
                comment.getCreatedAt()
        );
    }

    private Map<Long, String> loadAuthorNames(Set<Long> userIds) {
        if (userIds.isEmpty()) {
            return Collections.emptyMap();
        }
        return userRepository.findAllById(userIds).stream()
                .collect(Collectors.toMap(
                        User::getId,
                        u -> u.getFullName() != null && !u.getFullName().isBlank()
                                ? u.getFullName()
                                : "User #" + u.getId(),
                        (a, b) -> a
                ));
    }

    private int safeInt(Integer value) {
        return value != null ? value : 0;
    }
}
