package com.interviewsystem.backend.evaluation.repository;

import com.interviewsystem.backend.evaluation.entity.Evaluation;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.Collection;
import java.util.List;
import java.util.Optional;

public interface EvaluationRepository extends JpaRepository<Evaluation, Long> {
    Optional<Evaluation> findByAnswerId(Long answerId);
    List<Evaluation> findByAnswerIdIn(Collection<Long> answerIds);
}
