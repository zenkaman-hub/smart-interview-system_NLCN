package com.interviewsystem.backend.catalog.controller;

import com.interviewsystem.backend.catalog.dto.FieldResponse;
import com.interviewsystem.backend.catalog.dto.InterviewTypeResponse;
import com.interviewsystem.backend.catalog.dto.PositionResponse;
import com.interviewsystem.backend.catalog.dto.TopicResponse;
import com.interviewsystem.backend.catalog.service.CatalogService;
import com.interviewsystem.backend.common.dto.ApiResponse;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;

@RestController
@RequestMapping("/api/v1/catalog")
@RequiredArgsConstructor
public class CatalogController {

    private final CatalogService catalogService;

    @GetMapping("/fields")
    public ApiResponse<List<FieldResponse>> listFields() {
        return ApiResponse.ok(catalogService.listActiveFields());
    }

    @GetMapping("/positions")
    public ApiResponse<List<PositionResponse>> listPositions(
            @RequestParam(required = false) Long fieldId
    ) {
        return ApiResponse.ok(catalogService.listActivePositions(fieldId));
    }

    @GetMapping("/topics")
    public ApiResponse<List<TopicResponse>> listTopics(
            @RequestParam(required = false) Long positionId
    ) {
        return ApiResponse.ok(catalogService.listActiveTopics(positionId));
    }

    @GetMapping("/interview-types")
    public ApiResponse<List<InterviewTypeResponse>> listInterviewTypes() {
        return ApiResponse.ok(catalogService.listActiveInterviewTypes());
    }
}
