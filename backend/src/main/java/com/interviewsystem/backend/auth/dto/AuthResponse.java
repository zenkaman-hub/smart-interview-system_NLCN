package com.interviewsystem.backend.auth.dto;

import com.interviewsystem.backend.user.dto.UserResponse;

public record AuthResponse(
        String accessToken,
        String refreshToken,
        UserResponse user
) {
}
