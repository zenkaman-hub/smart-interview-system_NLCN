package com.interviewsystem.backend.catalog.repository;

import com.interviewsystem.backend.catalog.entity.InterviewType;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.Optional;

public interface InterviewTypeRepository extends JpaRepository<InterviewType, Long> {

    List<InterviewType> findByIsActiveTrueOrderByTypeNameAsc();

    List<InterviewType> findAllByOrderByTypeNameAsc();

    Optional<InterviewType> findByTypeCode(String typeCode);

    boolean existsByTypeCode(String typeCode);

    boolean existsByTypeName(String typeName);
}
