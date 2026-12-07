package com.interviewsystem.backend.report.controller;

import com.interviewsystem.backend.common.dto.ApiResponse;
import com.interviewsystem.backend.report.dto.ProgressResponse;
import com.interviewsystem.backend.report.service.ReportService;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/v1/progress")
public class ProgressController {

    private final ReportService reportService;

    public ProgressController(ReportService reportService) {
        this.reportService = reportService;
    }

    @GetMapping
    public ApiResponse<ProgressResponse> getProgress(@RequestParam(defaultValue = "30") int days) {
        return ApiResponse.ok(reportService.getProgress(days));
    }
}
