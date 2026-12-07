package com.interviewsystem.backend.report.controller;

import com.interviewsystem.backend.common.dto.ApiResponse;
import com.interviewsystem.backend.report.dto.SessionReportResponse;
import com.interviewsystem.backend.report.service.ReportService;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/v1/reports")
public class ReportController {

    private final ReportService reportService;

    public ReportController(ReportService reportService) {
        this.reportService = reportService;
    }

    @GetMapping("/{sessionId}")
    public ApiResponse<SessionReportResponse> getSessionReport(@PathVariable Long sessionId) {
        return ApiResponse.ok(reportService.getSessionReport(sessionId));
    }
}
