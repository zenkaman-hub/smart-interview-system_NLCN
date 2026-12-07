package com.interviewsystem.backend.catalog.repository;

import com.interviewsystem.backend.catalog.entity.Field;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.Optional;

public interface FieldRepository extends JpaRepository<Field, Long> {

    List<Field> findByIsActiveTrueOrderByFieldNameAsc();

    List<Field> findAllByOrderByFieldNameAsc();

    Optional<Field> findByFieldCode(String fieldCode);

    boolean existsByFieldCode(String fieldCode);

    boolean existsByFieldName(String fieldName);
}
