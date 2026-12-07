package com.interviewsystem.backend.interview.controller;

import com.interviewsystem.backend.common.dto.ApiResponse;
import com.interviewsystem.backend.interview.dto.CreateSessionRequest;
import com.interviewsystem.backend.interview.dto.InterviewSessionDetailResponse;
import com.interviewsystem.backend.interview.dto.SessionQuestionItemResponse;
import com.interviewsystem.backend.interview.service.InterviewSessionService;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/v1/sessions")
@RequiredArgsConstructor
public class InterviewSessionController {

    private final InterviewSessionService interviewSessionService;

    @PostMapping
    public ResponseEntity<ApiResponse<InterviewSessionDetailResponse>> createSession(
            @Valid @RequestBody CreateSessionRequest request
    ) {
        InterviewSessionDetailResponse response = interviewSessionService.createSession(request);
        return ResponseEntity.status(HttpStatus.CREATED)
                .body(ApiResponse.ok(response, "Interview session created"));
    }

    @GetMapping("/{sessionId}")
    public ResponseEntity<ApiResponse<InterviewSessionDetailResponse>> getSession(
            @PathVariable Long sessionId
    ) {
        InterviewSessionDetailResponse response = interviewSessionService.getSession(sessionId);
        return ResponseEntity.ok(ApiResponse.ok(response));
    }

    @PostMapping("/{sessionId}/start")
    public ResponseEntity<ApiResponse<InterviewSessionDetailResponse>> startSession(
            @PathVariable Long sessionId
    ) {
        InterviewSessionDetailResponse response = interviewSessionService.startSession(sessionId);
        return ResponseEntity.ok(ApiResponse.ok(response, "Interview session started"));
    }

    @PostMapping("/{sessionId}/questions/{sessionQuestionId}/follow-up")
    public ResponseEntity<ApiResponse<SessionQuestionItemResponse>> createFollowUp(
            @PathVariable Long sessionId,
            @PathVariable Long sessionQuestionId
    ) {
        SessionQuestionItemResponse response = interviewSessionService.createFollowUp(sessionId, sessionQuestionId);
        return ResponseEntity.status(HttpStatus.CREATED)
                .body(ApiResponse.ok(response, "Follow-up question generated"));
    }
}
