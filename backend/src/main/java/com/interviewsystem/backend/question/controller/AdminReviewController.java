package com.interviewsystem.backend.question.controller;

import com.interviewsystem.backend.common.dto.ApiResponse;
import com.interviewsystem.backend.common.dto.PageResponse;
import com.interviewsystem.backend.question.dto.ModerationLogResponse;
import com.interviewsystem.backend.question.dto.QuestionResponse;
import com.interviewsystem.backend.question.dto.ReviewDecisionRequest;
import com.interviewsystem.backend.question.service.QuestionModerationService;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Pageable;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;

@RestController
@RequestMapping("/api/v1/admin/review")
@RequiredArgsConstructor
public class AdminReviewController {

    private final QuestionModerationService moderationService;

    @GetMapping("/queue")
    public ApiResponse<PageResponse<QuestionResponse>> getReviewQueue(
            @RequestParam(defaultValue = "0") int page,
            @RequestParam(defaultValue = "20") int size
    ) {
        int clampedSize = Math.min(Math.max(size, 1), 100);
        Pageable pageable = PageRequest.of(Math.max(page, 0), clampedSize);
        return ApiResponse.ok(moderationService.getReviewQueue(pageable));
    }

    @PostMapping("/{questionId}/decision")
    public ApiResponse<QuestionResponse> decide(
            @PathVariable Long questionId,
            @Valid @RequestBody ReviewDecisionRequest request
    ) {
        return ApiResponse.ok(moderationService.decide(questionId, request), "Review decision recorded");
    }

    @GetMapping("/{questionId}/logs")
    public ApiResponse<List<ModerationLogResponse>> getLogs(@PathVariable Long questionId) {
        return ApiResponse.ok(moderationService.getModerationLogs(questionId));
    }
}
