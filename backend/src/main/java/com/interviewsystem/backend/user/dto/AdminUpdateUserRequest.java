package com.interviewsystem.backend.user.dto;

public record AdminUpdateUserRequest(
        String status,
        String role
) {
}
