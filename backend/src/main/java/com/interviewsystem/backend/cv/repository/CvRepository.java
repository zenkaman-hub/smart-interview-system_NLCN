package com.interviewsystem.backend.cv.repository;

import com.interviewsystem.backend.cv.entity.Cv;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;

public interface CvRepository extends JpaRepository<Cv, Long> {

    List<Cv> findByUserIdOrderByCreatedAtDesc(Long userId);
}
