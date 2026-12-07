package com.interviewsystem.backend.answer.repository;

import com.interviewsystem.backend.answer.entity.Transcript;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.Collection;
import java.util.List;
import java.util.Optional;

public interface TranscriptRepository extends JpaRepository<Transcript, Long> {
    Optional<Transcript> findByAnswerId(Long answerId);
    List<Transcript> findByAnswerIdIn(Collection<Long> answerIds);
}
