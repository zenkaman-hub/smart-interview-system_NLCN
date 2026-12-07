package com.interviewsystem.backend.catalog.repository;

import com.interviewsystem.backend.catalog.entity.Position;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.util.List;
import java.util.Optional;

public interface PositionRepository extends JpaRepository<Position, Long> {

    @Query("""
            SELECT p FROM Position p
            JOIN FETCH p.field f
            WHERE p.isActive = true AND f.isActive = true
            ORDER BY p.positionName ASC
            """)
    List<Position> findActiveWithField();

    @Query("""
            SELECT p FROM Position p
            JOIN FETCH p.field f
            WHERE p.isActive = true AND f.id = :fieldId
            ORDER BY p.positionName ASC
            """)
    List<Position> findActiveByFieldId(@Param("fieldId") Long fieldId);

    @Query("""
            SELECT p FROM Position p
            JOIN FETCH p.field f
            ORDER BY f.fieldName ASC, p.positionName ASC
            """)
    List<Position> findAllWithField();

    @Query("""
            SELECT p FROM Position p
            JOIN FETCH p.field f
            WHERE f.id = :fieldId
            ORDER BY p.positionName ASC
            """)
    List<Position> findAllByFieldIdWithField(@Param("fieldId") Long fieldId);

    Optional<Position> findByPositionCode(String positionCode);

    boolean existsByPositionCode(String positionCode);

    boolean existsByFieldIdAndPositionName(Long fieldId, String positionName);
}
