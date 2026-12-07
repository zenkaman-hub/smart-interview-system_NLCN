package com.interviewsystem.backend.answer.controller;

import com.interviewsystem.backend.answer.dto.AnswerSubmitResponse;
import com.interviewsystem.backend.answer.dto.AudioProcessResponse;
import com.interviewsystem.backend.answer.dto.SubmitAnswerRequest;
import com.interviewsystem.backend.answer.service.AnswerService;
import com.interviewsystem.backend.common.dto.ApiResponse;
import jakarta.validation.Valid;
import org.springframework.core.io.Resource;
import org.springframework.http.ContentDisposition;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.multipart.MultipartFile;

@RestController
@RequestMapping("/api/v1")
public class AnswerController {

    private final AnswerService answerService;

    public AnswerController(AnswerService answerService) {
        this.answerService = answerService;
    }

    @PostMapping(
            value = "/sessions/{sessionId}/questions/{sessionQuestionId}/audio",
            consumes = MediaType.MULTIPART_FORM_DATA_VALUE
    )
    public ApiResponse<AudioProcessResponse> uploadAudio(
            @PathVariable Long sessionId,
            @PathVariable Long sessionQuestionId,
            @RequestParam("file") MultipartFile file
    ) {
        return ApiResponse.ok(answerService.processAudio(sessionId, sessionQuestionId, file), "Audio processed");
    }

    @PutMapping("/sessions/{sessionId}/questions/{sessionQuestionId}/answer")
    public ApiResponse<AnswerSubmitResponse> submitAnswer(
            @PathVariable Long sessionId,
            @PathVariable Long sessionQuestionId,
            @Valid @RequestBody SubmitAnswerRequest request
    ) {
        return ApiResponse.ok(answerService.submitAnswer(sessionId, sessionQuestionId, request), "Answer saved");
    }

    @GetMapping("/answers/{answerId}/audio")
    public ResponseEntity<Resource> streamAudio(@PathVariable Long answerId) {
        AnswerService.AudioStreamResult result = answerService.loadAudio(answerId);
        return ResponseEntity.ok()
                .contentType(result.mediaType())
                .header(
                        HttpHeaders.CONTENT_DISPOSITION,
                        ContentDisposition.inline().filename(result.filename()).build().toString()
                )
                .body(result.resource());
    }
}
