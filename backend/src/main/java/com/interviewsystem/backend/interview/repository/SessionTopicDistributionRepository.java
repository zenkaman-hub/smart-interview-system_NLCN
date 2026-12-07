package com.interviewsystem.backend.interview.repository;

import com.interviewsystem.backend.interview.entity.SessionTopicDistribution;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;

public interface SessionTopicDistributionRepository extends JpaRepository<SessionTopicDistribution, Long> {

    List<SessionTopicDistribution> findBySessionIdOrderByIdAsc(Long sessionId);
}
