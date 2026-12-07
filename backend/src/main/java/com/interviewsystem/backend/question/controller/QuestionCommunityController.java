package com.interviewsystem.backend.question.controller;

import com.interviewsystem.backend.common.dto.ApiResponse;
import com.interviewsystem.backend.common.dto.PageResponse;
import com.interviewsystem.backend.question.dto.CreateCommentRequest;
import com.interviewsystem.backend.question.dto.QuestionBrowseResponse;
import com.interviewsystem.backend.question.dto.QuestionCommentResponse;
import com.interviewsystem.backend.question.dto.QuestionStarResponse;
import com.interviewsystem.backend.question.service.QuestionCommunityService;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;

@RestController
@RequestMapping("/api/v1/questions")
@RequiredArgsConstructor
public class QuestionCommunityController {

    private final QuestionCommunityService questionCommunityService;

    @GetMapping("/browse")
    public ApiResponse<PageResponse<QuestionBrowseResponse>> browseQuestions(
            @RequestParam(required = false) String q,
            @RequestParam(required = false) Long positionId,
            @RequestParam(required = false) Long topicId,
            @RequestParam(required = false) String difficulty,
            @RequestParam(defaultValue = "newest") String sort,
            @RequestParam(defaultValue = "0") int page,
            @RequestParam(defaultValue = "20") int size
    ) {
        return ApiResponse.ok(questionCommunityService.browseQuestions(
                q, positionId, topicId, difficulty, sort, page, size
        ));
    }

    @GetMapping("/{questionId}")
    public ApiResponse<QuestionBrowseResponse> getQuestionDetail(@PathVariable Long questionId) {
        return ApiResponse.ok(questionCommunityService.getQuestionDetail(questionId));
    }

    @GetMapping("/{questionId}/star")
    public ApiResponse<QuestionStarResponse> getStarStatus(@PathVariable Long questionId) {
        return ApiResponse.ok(questionCommunityService.getStarStatus(questionId));
    }

    @PostMapping("/{questionId}/star")
    public ApiResponse<QuestionStarResponse> toggleStar(@PathVariable Long questionId) {
        QuestionStarResponse response = questionCommunityService.toggleStar(questionId);
        return ApiResponse.ok(response, response.starred() ? "Question starred" : "Question unstarred");
    }

    @GetMapping("/{questionId}/comments")
    public ApiResponse<List<QuestionCommentResponse>> listComments(@PathVariable Long questionId) {
        return ApiResponse.ok(questionCommunityService.listComments(questionId));
    }

    @PostMapping("/{questionId}/comments")
    @ResponseStatus(HttpStatus.CREATED)
    public ApiResponse<QuestionCommentResponse> addComment(
            @PathVariable Long questionId,
            @Valid @RequestBody CreateCommentRequest request
    ) {
        return ApiResponse.ok(questionCommunityService.addComment(questionId, request), "Comment added");
    }

    @DeleteMapping("/{questionId}/comments/{commentId}")
    public ApiResponse<Void> deleteComment(
            @PathVariable Long questionId,
            @PathVariable Long commentId
    ) {
        questionCommunityService.deleteComment(questionId, commentId);
        return ApiResponse.ok(null, "Comment deleted");
    }
}
