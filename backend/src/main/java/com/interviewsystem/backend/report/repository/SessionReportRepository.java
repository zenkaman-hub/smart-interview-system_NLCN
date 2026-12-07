package com.interviewsystem.backend.report.repository;

import com.interviewsystem.backend.report.entity.SessionReport;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.Optional;

public interface SessionReportRepository extends JpaRepository<SessionReport, Long> {
    Optional<SessionReport> findBySessionId(Long sessionId);
    boolean existsBySessionId(Long sessionId);
}
