package com.interviewsystem.backend.cv.dto;

import java.time.LocalDateTime;
import java.util.Map;

public record CvResponse(
        Long id,
        Long userId,
        String fileName,
        Long fileSize,
        String mimeType,
        String parseStatus,
        Map<String, Object> parsedProfile,
        LocalDateTime createdAt,
        LocalDateTime updatedAt
) {
}
