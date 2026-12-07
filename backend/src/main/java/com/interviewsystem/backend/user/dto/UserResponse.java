package com.interviewsystem.backend.user.dto;

import com.interviewsystem.backend.user.entity.User;

import java.time.LocalDateTime;

public record UserResponse(
        Long id,
        String fullName,
        String email,
        String role,
        String status,
        String targetLevel,
        LocalDateTime createdAt
) {
    public static UserResponse from(User user) {
        return new UserResponse(
                user.getId(),
                user.getFullName(),
                user.getEmail(),
                user.getRole(),
                user.getStatus(),
                user.getTargetLevel(),
                user.getCreatedAt()
        );
    }
}
