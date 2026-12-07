package com.interviewsystem.backend.user.repository;

import com.interviewsystem.backend.user.entity.User;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.util.Optional;

public interface UserRepository extends JpaRepository<User, Long> {

    Optional<User> findByEmail(String email);

    Optional<User> findByEmailIgnoreCase(String email);

    boolean existsByEmail(String email);

    boolean existsByEmailIgnoreCase(String email);

    @Query("""
            SELECT u FROM User u
            WHERE (:q IS NULL OR :q = ''
                   OR LOWER(u.fullName) LIKE LOWER(CONCAT('%', :q, '%'))
                   OR LOWER(u.email) LIKE LOWER(CONCAT('%', :q, '%')))
              AND (:role IS NULL OR :role = '' OR UPPER(u.role) = UPPER(:role))
              AND (:status IS NULL OR :status = '' OR UPPER(u.status) = UPPER(:status))
            """)
    Page<User> searchUsers(
            @Param("q") String q,
            @Param("role") String role,
            @Param("status") String status,
            Pageable pageable
    );
}
