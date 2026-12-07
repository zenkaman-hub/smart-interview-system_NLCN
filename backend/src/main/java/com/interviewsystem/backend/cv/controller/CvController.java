package com.interviewsystem.backend.cv.controller;

import com.interviewsystem.backend.common.dto.ApiResponse;
import com.interviewsystem.backend.cv.dto.CvResponse;
import com.interviewsystem.backend.cv.service.CvService;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.multipart.MultipartFile;

import java.util.List;

@RestController
@RequestMapping("/api/v1/cvs")
public class CvController {

    private final CvService cvService;

    public CvController(CvService cvService) {
        this.cvService = cvService;
    }

    @PostMapping(value = "/upload", consumes = MediaType.MULTIPART_FORM_DATA_VALUE)
    @ResponseStatus(HttpStatus.CREATED)
    public ApiResponse<CvResponse> uploadCv(@RequestParam("file") MultipartFile file) {
        return ApiResponse.ok(cvService.uploadCv(file), "CV uploaded");
    }

    @GetMapping
    public ApiResponse<List<CvResponse>> listMyCvs() {
        return ApiResponse.ok(cvService.listMyCvs());
    }

    @GetMapping("/{cvId}")
    public ApiResponse<CvResponse> getCv(@PathVariable Long cvId) {
        return ApiResponse.ok(cvService.getCv(cvId));
    }

    @DeleteMapping("/{cvId}")
    public ApiResponse<Void> deleteCv(@PathVariable Long cvId) {
        cvService.deleteCv(cvId);
        return ApiResponse.ok(null, "CV deleted");
    }
}
