package com.interviewsystem.backend.interview.repository;

import com.interviewsystem.backend.interview.entity.SessionQuestion;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.Optional;

public interface SessionQuestionRepository extends JpaRepository<SessionQuestion, Long> {
    List<SessionQuestion> findBySessionIdOrderBySequenceNumberAsc(Long sessionId);
    Optional<SessionQuestion> findByIdAndSessionId(Long id, Long sessionId);
    List<SessionQuestion> findByParentSessionQuestionId(Long parentSessionQuestionId);
    int countBySessionId(Long sessionId);
}
