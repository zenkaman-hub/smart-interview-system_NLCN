package com.interviewsystem.backend.question.repository;

import com.interviewsystem.backend.question.entity.QuestionStar;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.Collection;
import java.util.List;
import java.util.Optional;

public interface QuestionStarRepository extends JpaRepository<QuestionStar, Long> {

    Optional<QuestionStar> findByQuestionIdAndUserId(Long questionId, Long userId);

    boolean existsByQuestionIdAndUserId(Long questionId, Long userId);

    List<QuestionStar> findByUserIdAndQuestionIdIn(Long userId, Collection<Long> questionIds);

    long countByQuestionId(Long questionId);
}
