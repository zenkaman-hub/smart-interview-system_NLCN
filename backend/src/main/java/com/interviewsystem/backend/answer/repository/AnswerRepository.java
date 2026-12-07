package com.interviewsystem.backend.answer.repository;

import com.interviewsystem.backend.answer.entity.Answer;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.Collection;
import java.util.List;
import java.util.Optional;

public interface AnswerRepository extends JpaRepository<Answer, Long> {
    Optional<Answer> findBySessionQuestionId(Long sessionQuestionId);
    List<Answer> findBySessionQuestionIdIn(Collection<Long> sessionQuestionIds);
}
