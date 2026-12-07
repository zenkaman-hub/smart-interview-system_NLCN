package com.interviewsystem.backend.question.repository;

import com.interviewsystem.backend.question.entity.QuestionModerationLog;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;

public interface QuestionModerationLogRepository extends JpaRepository<QuestionModerationLog, Long> {

    List<QuestionModerationLog> findByQuestionIdOrderByCreatedAtDesc(Long questionId);
}
