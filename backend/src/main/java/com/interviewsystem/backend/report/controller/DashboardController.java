package com.interviewsystem.backend.report.controller;

import com.interviewsystem.backend.common.dto.ApiResponse;
import com.interviewsystem.backend.report.dto.DashboardSummaryResponse;
import com.interviewsystem.backend.report.service.ReportService;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/v1/dashboard")
public class DashboardController {

    private final ReportService reportService;

    public DashboardController(ReportService reportService) {
        this.reportService = reportService;
    }

    @GetMapping("/summary")
    public ApiResponse<DashboardSummaryResponse> getDashboardSummary() {
        return ApiResponse.ok(reportService.getDashboardSummary());
    }
}
