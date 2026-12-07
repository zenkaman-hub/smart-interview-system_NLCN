package com.interviewsystem.backend.report.dto;

public record ConceptCheckDto(
        String concept,
        String status,
        String evidence
) {
}
