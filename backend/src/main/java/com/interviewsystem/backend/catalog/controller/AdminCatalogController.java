package com.interviewsystem.backend.catalog.controller;

import com.interviewsystem.backend.catalog.dto.FieldRequest;
import com.interviewsystem.backend.catalog.dto.FieldResponse;
import com.interviewsystem.backend.catalog.dto.InterviewTopicRequest;
import com.interviewsystem.backend.catalog.dto.InterviewTopicResponse;
import com.interviewsystem.backend.catalog.dto.InterviewTypeRequest;
import com.interviewsystem.backend.catalog.dto.InterviewTypeResponse;
import com.interviewsystem.backend.catalog.dto.PositionRequest;
import com.interviewsystem.backend.catalog.dto.PositionResponse;
import com.interviewsystem.backend.catalog.dto.TopicRequest;
import com.interviewsystem.backend.catalog.dto.TopicResponse;
import com.interviewsystem.backend.catalog.service.CatalogService;
import com.interviewsystem.backend.common.dto.ApiResponse;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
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

import java.util.List;

@RestController
@RequestMapping("/api/v1/admin/catalog")
@RequiredArgsConstructor
public class AdminCatalogController {

    private final CatalogService catalogService;

    // -------------------------------------------------------------------------
    // Fields
    // -------------------------------------------------------------------------

    @GetMapping("/fields")
    public ApiResponse<List<FieldResponse>> listFields() {
        return ApiResponse.ok(catalogService.listAllFields());
    }

    @PostMapping("/fields")
    @ResponseStatus(HttpStatus.CREATED)
    public ApiResponse<FieldResponse> createField(@Valid @RequestBody FieldRequest request) {
        return ApiResponse.ok(catalogService.createField(request), "Field created");
    }

    @PutMapping("/fields/{id}")
    public ApiResponse<FieldResponse> updateField(
            @PathVariable Long id,
            @Valid @RequestBody FieldRequest request
    ) {
        return ApiResponse.ok(catalogService.updateField(id, request), "Field updated");
    }

    @DeleteMapping("/fields/{id}")
    public ApiResponse<Void> deleteField(@PathVariable Long id) {
        catalogService.deleteField(id);
        return ApiResponse.ok(null, "Field deleted");
    }

    // -------------------------------------------------------------------------
    // Positions
    // -------------------------------------------------------------------------

    @GetMapping("/positions")
    public ApiResponse<List<PositionResponse>> listPositions(
            @RequestParam(required = false) Long fieldId
    ) {
        return ApiResponse.ok(catalogService.listAllPositions(fieldId));
    }

    @PostMapping("/positions")
    @ResponseStatus(HttpStatus.CREATED)
    public ApiResponse<PositionResponse> createPosition(@Valid @RequestBody PositionRequest request) {
        return ApiResponse.ok(catalogService.createPosition(request), "Position created");
    }

    @PutMapping("/positions/{id}")
    public ApiResponse<PositionResponse> updatePosition(
            @PathVariable Long id,
            @Valid @RequestBody PositionRequest request
    ) {
        return ApiResponse.ok(catalogService.updatePosition(id, request), "Position updated");
    }

    @DeleteMapping("/positions/{id}")
    public ApiResponse<Void> deletePosition(@PathVariable Long id) {
        catalogService.deletePosition(id);
        return ApiResponse.ok(null, "Position deleted");
    }

    // -------------------------------------------------------------------------
    // Topics
    // -------------------------------------------------------------------------

    @GetMapping("/topics")
    public ApiResponse<List<TopicResponse>> listTopics() {
        return ApiResponse.ok(catalogService.listAllTopics());
    }

    @PostMapping("/topics")
    @ResponseStatus(HttpStatus.CREATED)
    public ApiResponse<TopicResponse> createTopic(@Valid @RequestBody TopicRequest request) {
        return ApiResponse.ok(catalogService.createTopic(request), "Topic created");
    }

    @PutMapping("/topics/{id}")
    public ApiResponse<TopicResponse> updateTopic(
            @PathVariable Long id,
            @Valid @RequestBody TopicRequest request
    ) {
        return ApiResponse.ok(catalogService.updateTopic(id, request), "Topic updated");
    }

    @DeleteMapping("/topics/{id}")
    public ApiResponse<Void> deleteTopic(@PathVariable Long id) {
        catalogService.deleteTopic(id);
        return ApiResponse.ok(null, "Topic deleted");
    }

    // -------------------------------------------------------------------------
    // Interview Types
    // -------------------------------------------------------------------------

    @GetMapping("/interview-types")
    public ApiResponse<List<InterviewTypeResponse>> listInterviewTypes() {
        return ApiResponse.ok(catalogService.listAllInterviewTypes());
    }

    @PostMapping("/interview-types")
    @ResponseStatus(HttpStatus.CREATED)
    public ApiResponse<InterviewTypeResponse> createInterviewType(
            @Valid @RequestBody InterviewTypeRequest request
    ) {
        return ApiResponse.ok(catalogService.createInterviewType(request), "Interview type created");
    }

    @PutMapping("/interview-types/{id}")
    public ApiResponse<InterviewTypeResponse> updateInterviewType(
            @PathVariable Long id,
            @Valid @RequestBody InterviewTypeRequest request
    ) {
        return ApiResponse.ok(catalogService.updateInterviewType(id, request), "Interview type updated");
    }

    @DeleteMapping("/interview-types/{id}")
    public ApiResponse<Void> deleteInterviewType(@PathVariable Long id) {
        catalogService.deleteInterviewType(id);
        return ApiResponse.ok(null, "Interview type deleted");
    }

    // -------------------------------------------------------------------------
    // Interview Topics
    // -------------------------------------------------------------------------

    @GetMapping("/interview-topics")
    public ApiResponse<List<InterviewTopicResponse>> listInterviewTopics(
            @RequestParam(required = false) Long positionId
    ) {
        return ApiResponse.ok(catalogService.listInterviewTopics(positionId));
    }

    @PostMapping("/interview-topics")
    @ResponseStatus(HttpStatus.CREATED)
    public ApiResponse<InterviewTopicResponse> createInterviewTopic(
            @Valid @RequestBody InterviewTopicRequest request
    ) {
        return ApiResponse.ok(catalogService.createInterviewTopic(request), "Interview topic created");
    }

    @PutMapping("/interview-topics/{id}")
    public ApiResponse<InterviewTopicResponse> updateInterviewTopic(
            @PathVariable Long id,
            @Valid @RequestBody InterviewTopicRequest request
    ) {
        return ApiResponse.ok(catalogService.updateInterviewTopic(id, request), "Interview topic updated");
    }

    @DeleteMapping("/interview-topics/{id}")
    public ApiResponse<Void> deleteInterviewTopic(@PathVariable Long id) {
        catalogService.deleteInterviewTopic(id);
        return ApiResponse.ok(null, "Interview topic deleted");
    }
}
