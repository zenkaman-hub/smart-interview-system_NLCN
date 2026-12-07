package com.interviewsystem.backend.common.dto;

import com.fasterxml.jackson.annotation.JsonInclude;
import org.slf4j.MDC;

import java.time.Instant;

@JsonInclude(JsonInclude.Include.NON_NULL)
public record ApiResponse<T>(
        boolean success,
        T data,
        String message,
        String errorCode,
        String correlationId,
        Instant timestamp
) {
    public static <T> ApiResponse<T> ok(T data) {
        return ok(data, "OK");
    }

    public static <T> ApiResponse<T> ok(T data, String message) {
        return new ApiResponse<>(
                true,
                data,
                message,
                null,
                MDC.get("correlationId"),
                Instant.now()
        );
    }

    public static <T> ApiResponse<T> error(String errorCode, String message) {
        return error(errorCode, message, null);
    }

    public static <T> ApiResponse<T> error(String errorCode, String message, T details) {
        return new ApiResponse<>(
                false,
                details,
                message,
                errorCode,
                MDC.get("correlationId"),
                Instant.now()
        );
    }
}
