package com.interviewsystem.backend.interview.repository;

import com.interviewsystem.backend.interview.entity.InterviewConfig;
import org.springframework.data.jpa.repository.JpaRepository;

public interface InterviewConfigRepository extends JpaRepository<InterviewConfig, Long> {
}
