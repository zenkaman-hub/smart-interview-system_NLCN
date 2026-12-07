package com.interviewsystem.backend.question.controller;

import com.interviewsystem.backend.common.dto.ApiResponse;
import com.interviewsystem.backend.common.dto.PageResponse;
import com.interviewsystem.backend.question.dto.AdminQuestionRequest;
import com.interviewsystem.backend.question.dto.QuestionResponse;
import com.interviewsystem.backend.question.service.AdminQuestionService;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Pageable;
import org.springframework.data.domain.Sort;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/v1/admin/questions")
@RequiredArgsConstructor
public class AdminQuestionController {

    private final AdminQuestionService adminQuestionService;

    @GetMapping
    public ApiResponse<PageResponse<QuestionResponse>> listQuestions(
            @RequestParam(required = false) String status,
            @RequestParam(required = false) Long positionId,
            @RequestParam(required = false) Long topicId,
            @RequestParam(required = false) String difficulty,
            @RequestParam(required = false) String q,
            @RequestParam(defaultValue = "0") int page,
            @RequestParam(defaultValue = "20") int size
    ) {
        int clampedSize = Math.min(Math.max(size, 1), 100);
        Pageable pageable = PageRequest.of(Math.max(page, 0), clampedSize, Sort.by(Sort.Direction.DESC, "createdAt"));
        return ApiResponse.ok(adminQuestionService.listQuestions(status, positionId, topicId, difficulty, q, pageable));
    }

    @GetMapping("/{id}")
    public ApiResponse<QuestionResponse> getQuestion(@PathVariable Long id) {
        return ApiResponse.ok(adminQuestionService.getQuestion(id));
    }

    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    public ApiResponse<QuestionResponse> createQuestion(@Valid @RequestBody AdminQuestionRequest request) {
        return ApiResponse.ok(adminQuestionService.createQuestion(request), "Question created");
    }

    @PutMapping("/{id}")
    public ApiResponse<QuestionResponse> updateQuestion(
            @PathVariable Long id,
            @Valid @RequestBody AdminQuestionRequest request
    ) {
        return ApiResponse.ok(adminQuestionService.updateQuestion(id, request), "Question updated");
    }

    @DeleteMapping("/{id}")
    public ApiResponse<Void> deleteQuestion(@PathVariable Long id) {
        adminQuestionService.deleteQuestion(id);
        return ApiResponse.ok(null, "Question deleted");
    }
}
