package com.interviewsystem.backend.question.repository;

import com.interviewsystem.backend.question.entity.Question;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.JpaSpecificationExecutor;

import java.util.List;
import java.util.Optional;

public interface QuestionRepository extends JpaRepository<Question, Long>, JpaSpecificationExecutor<Question> {

    List<Question> findByContributorIdOrderByCreatedAtDesc(Long contributorId);

    Page<Question> findByStatusOrderByCreatedAtAsc(String status, Pageable pageable);

    Optional<Question> findByQuestionCode(String questionCode);

    boolean existsByQuestionCode(String questionCode);
}
