package com.interviewsystem.backend.report.controller;

import com.interviewsystem.backend.common.dto.ApiResponse;
import com.interviewsystem.backend.common.dto.PageResponse;
import com.interviewsystem.backend.report.dto.HistoryItemResponse;
import com.interviewsystem.backend.report.service.ReportService;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/v1/history")
public class HistoryController {

    private final ReportService reportService;

    public HistoryController(ReportService reportService) {
        this.reportService = reportService;
    }

    @GetMapping
    public ApiResponse<PageResponse<HistoryItemResponse>> getHistory(
            @RequestParam(defaultValue = "0") int page,
            @RequestParam(defaultValue = "10") int size,
            @RequestParam(required = false) Long positionId,
            @RequestParam(required = false) String sessionMode
    ) {
        return ApiResponse.ok(reportService.getHistory(page, size, positionId, sessionMode));
    }
}
