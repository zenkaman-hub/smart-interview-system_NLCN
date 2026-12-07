package com.interviewsystem.backend.question.repository;

import com.interviewsystem.backend.question.entity.QuestionComment;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.util.Collection;
import java.util.List;

public interface QuestionCommentRepository extends JpaRepository<QuestionComment, Long> {

    interface QuestionCommentCount {
        Long getQuestionId();
        Long getCount();
    }

    List<QuestionComment> findByQuestionIdOrderByCreatedAtDesc(Long questionId);

    long countByQuestionId(Long questionId);

    @Query("""
            SELECT c.questionId AS questionId, COUNT(c) AS count
            FROM QuestionComment c
            WHERE c.questionId IN :questionIds
            GROUP BY c.questionId
            """)
    List<QuestionCommentCount> countByQuestionIdIn(@Param("questionIds") Collection<Long> questionIds);
}
