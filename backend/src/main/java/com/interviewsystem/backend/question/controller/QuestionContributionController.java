package com.interviewsystem.backend.question.controller;

import com.interviewsystem.backend.common.dto.ApiResponse;
import com.interviewsystem.backend.question.dto.CheckDuplicatesRequest;
import com.interviewsystem.backend.question.dto.ContributeQuestionRequest;
import com.interviewsystem.backend.question.dto.QuestionResponse;
import com.interviewsystem.backend.question.dto.SuggestMetadataRequest;
import com.interviewsystem.backend.question.service.QuestionContributionService;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/v1/questions")
@RequiredArgsConstructor
public class QuestionContributionController {

    private final QuestionContributionService contributionService;

    @PostMapping("/suggest-metadata")
    public ApiResponse<Map<String, Object>> suggestMetadata(
            @Valid @RequestBody SuggestMetadataRequest request
    ) {
        return ApiResponse.ok(contributionService.suggestMetadata(request));
    }

    @PostMapping("/check-duplicates")
    public ApiResponse<Map<String, Object>> checkDuplicates(
            @Valid @RequestBody CheckDuplicatesRequest request
    ) {
        return ApiResponse.ok(contributionService.checkDuplicates(request));
    }

    @PostMapping("/contribute")
    @ResponseStatus(HttpStatus.CREATED)
    public ApiResponse<QuestionResponse> contribute(
            @Valid @RequestBody ContributeQuestionRequest request
    ) {
        return ApiResponse.ok(contributionService.contribute(request), "Question submitted for review");
    }

    @GetMapping("/my-contributions")
    public ApiResponse<List<QuestionResponse>> myContributions() {
        return ApiResponse.ok(contributionService.getMyContributions());
    }
}
