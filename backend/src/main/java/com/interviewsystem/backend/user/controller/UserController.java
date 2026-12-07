package com.interviewsystem.backend.user.controller;

import com.interviewsystem.backend.common.dto.ApiResponse;
import com.interviewsystem.backend.user.dto.ChangePasswordRequest;
import com.interviewsystem.backend.user.dto.UpdateProfileRequest;
import com.interviewsystem.backend.user.dto.UserResponse;
import com.interviewsystem.backend.user.service.UserService;
import jakarta.validation.Valid;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/v1/users")
public class UserController {

    private final UserService userService;

    public UserController(UserService userService) {
        this.userService = userService;
    }

    @GetMapping("/me")
    public ApiResponse<UserResponse> getMe() {
        return ApiResponse.ok(userService.getCurrentUserProfile());
    }

    @PutMapping("/me")
    public ApiResponse<UserResponse> updateMe(@Valid @RequestBody UpdateProfileRequest request) {
        return ApiResponse.ok(userService.updateCurrentUserProfile(request), "Profile updated");
    }

    @PutMapping("/me/password")
    public ApiResponse<Void> changePassword(@Valid @RequestBody ChangePasswordRequest request) {
        userService.changePassword(request);
        return ApiResponse.ok(null, "Password updated");
    }
}
