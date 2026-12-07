package com.interviewsystem.backend.catalog.repository;

import com.interviewsystem.backend.catalog.entity.Topic;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.util.List;
import java.util.Optional;

public interface TopicRepository extends JpaRepository<Topic, Long> {

    List<Topic> findByIsActiveTrueOrderByTopicNameAsc();

    List<Topic> findAllByOrderByTopicNameAsc();

    @Query("""
            SELECT DISTINCT it.topic FROM InterviewTopic it
            WHERE it.position.id = :positionId
              AND it.isActive = true
              AND it.topic.isActive = true
            ORDER BY it.topic.topicName ASC
            """)
    List<Topic> findActiveByPositionId(@Param("positionId") Long positionId);

    Optional<Topic> findByTopicCode(String topicCode);

    boolean existsByTopicCode(String topicCode);

    boolean existsByTopicName(String topicName);
}
