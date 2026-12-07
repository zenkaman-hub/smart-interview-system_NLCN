package com.interviewsystem.backend.evaluation.controller;

import com.interviewsystem.backend.common.dto.ApiResponse;
import com.interviewsystem.backend.evaluation.dto.SessionCompleteResponse;
import com.interviewsystem.backend.evaluation.dto.SessionStatusResponse;
import com.interviewsystem.backend.evaluation.service.SessionEvaluationService;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/v1/sessions")
public class SessionEvaluationController {

    private final SessionEvaluationService sessionEvaluationService;

    public SessionEvaluationController(SessionEvaluationService sessionEvaluationService) {
        this.sessionEvaluationService = sessionEvaluationService;
    }

    @PostMapping("/{sessionId}/complete")
    public ApiResponse<SessionCompleteResponse> completeSession(@PathVariable Long sessionId) {
        return ApiResponse.ok(sessionEvaluationService.completeSession(sessionId), "Session evaluation started");
    }

    @GetMapping("/{sessionId}/status")
    public ApiResponse<SessionStatusResponse> getSessionStatus(@PathVariable Long sessionId) {
        return ApiResponse.ok(sessionEvaluationService.getSessionStatus(sessionId));
    }
}
