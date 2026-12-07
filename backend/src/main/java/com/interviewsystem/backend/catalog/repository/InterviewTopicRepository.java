package com.interviewsystem.backend.catalog.repository;

import com.interviewsystem.backend.catalog.entity.InterviewTopic;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.util.List;

public interface InterviewTopicRepository extends JpaRepository<InterviewTopic, Long> {

    @Query("""
            SELECT it FROM InterviewTopic it
            JOIN FETCH it.position p
            JOIN FETCH it.topic t
            ORDER BY p.positionName ASC, t.topicName ASC
            """)
    List<InterviewTopic> findAllWithRelations();

    @Query("""
            SELECT it FROM InterviewTopic it
            JOIN FETCH it.position p
            JOIN FETCH it.topic t
            WHERE p.id = :positionId
            ORDER BY it.weight DESC, t.topicName ASC
            """)
    List<InterviewTopic> findByPositionIdWithRelations(@Param("positionId") Long positionId);

    boolean existsByPositionIdAndTopicId(Long positionId, Long topicId);
}
