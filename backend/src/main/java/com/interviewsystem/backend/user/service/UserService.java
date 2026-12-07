package com.interviewsystem.backend.user.service;

import com.interviewsystem.backend.common.dto.PageResponse;
import com.interviewsystem.backend.common.exception.AppException;
import com.interviewsystem.backend.common.exception.ErrorCode;
import com.interviewsystem.backend.common.security.SecurityUtils;
import com.interviewsystem.backend.user.dto.AdminUpdateUserRequest;
import com.interviewsystem.backend.user.dto.ChangePasswordRequest;
import com.interviewsystem.backend.user.dto.UpdateProfileRequest;
import com.interviewsystem.backend.user.dto.UserResponse;
import com.interviewsystem.backend.user.entity.User;
import com.interviewsystem.backend.user.repository.UserRepository;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Pageable;
import org.springframework.data.domain.Sort;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.Locale;
import java.util.Set;

@Service
public class UserService {

    private static final Set<String> ALLOWED_STATUSES = Set.of("ACTIVE", "LOCKED");
    private static final Set<String> ALLOWED_ROLES = Set.of("USER", "ADMIN");

    private final UserRepository userRepository;
    private final PasswordEncoder passwordEncoder;

    public UserService(UserRepository userRepository, PasswordEncoder passwordEncoder) {
        this.userRepository = userRepository;
        this.passwordEncoder = passwordEncoder;
    }

    @Transactional(readOnly = true)
    public UserResponse getCurrentUserProfile() {
        User user = findByIdOrThrow(SecurityUtils.currentUserId());
        return UserResponse.from(user);
    }

    @Transactional
    public UserResponse updateCurrentUserProfile(UpdateProfileRequest request) {
        User user = findByIdOrThrow(SecurityUtils.currentUserId());
        user.setFullName(request.fullName().trim());
        user.setTargetLevel(normalizeOptional(request.targetLevel()));
        return UserResponse.from(userRepository.save(user));
    }

    @Transactional
    public void changePassword(ChangePasswordRequest request) {
        User user = findByIdOrThrow(SecurityUtils.currentUserId());
        if (!passwordEncoder.matches(request.currentPassword(), user.getPasswordHash())) {
            throw new AppException(ErrorCode.BAD_REQUEST, "Current password is incorrect");
        }
        user.setPasswordHash(passwordEncoder.encode(request.newPassword()));
        userRepository.save(user);
    }

    @Transactional(readOnly = true)
    public PageResponse<UserResponse> listUsers(String q, String role, String status, int page, int size) {
        int safePage = Math.max(page, 0);
        int safeSize = Math.min(Math.max(size, 1), 100);
        Pageable pageable = PageRequest.of(safePage, safeSize, Sort.by(Sort.Direction.DESC, "createdAt"));

        String trimmedQ = normalizeOptional(q);
        String trimmedRole = normalizeOptional(role);
        String trimmedStatus = normalizeOptional(status);

        Page<UserResponse> result = userRepository
                .searchUsers(trimmedQ, trimmedRole, trimmedStatus, pageable)
                .map(UserResponse::from);
        return PageResponse.from(result);
    }

    @Transactional
    public UserResponse adminUpdateUser(Long targetUserId, AdminUpdateUserRequest request) {
        if (request == null || (isBlank(request.status()) && isBlank(request.role()))) {
            throw new AppException(ErrorCode.BAD_REQUEST, "At least one of status or role must be provided");
        }

        User target = findByIdOrThrow(targetUserId);
        Long currentAdminId = SecurityUtils.currentUserId();

        if (!isBlank(request.status())) {
            String normalizedStatus = request.status().trim().toUpperCase(Locale.ROOT);
            if (!ALLOWED_STATUSES.contains(normalizedStatus)) {
                throw new AppException(ErrorCode.BAD_REQUEST, "Invalid status. Allowed values: ACTIVE, LOCKED");
            }
            if (currentAdminId.equals(targetUserId) && !"ACTIVE".equals(normalizedStatus)) {
                throw new AppException(
                        ErrorCode.BUSINESS_RULE_VIOLATION,
                        "Administrators cannot lock their own account"
                );
            }
            target.setStatus(normalizedStatus);
        }

        if (!isBlank(request.role())) {
            String normalizedRole = request.role().trim().toUpperCase(Locale.ROOT);
            if (!ALLOWED_ROLES.contains(normalizedRole)) {
                throw new AppException(ErrorCode.BAD_REQUEST, "Invalid role. Allowed values: USER, ADMIN");
            }
            if (currentAdminId.equals(targetUserId) && !"ADMIN".equals(normalizedRole)) {
                throw new AppException(
                        ErrorCode.BUSINESS_RULE_VIOLATION,
                        "Administrators cannot remove their own ADMIN role"
                );
            }
            target.setRole(normalizedRole);
        }

        return UserResponse.from(userRepository.save(target));
    }

    public User findByIdOrThrow(Long userId) {
        return userRepository.findById(userId)
                .orElseThrow(() -> new AppException(ErrorCode.RESOURCE_NOT_FOUND, "User not found"));
    }

    private String normalizeOptional(String value) {
        if (value == null) {
            return null;
        }
        String trimmed = value.trim();
        return trimmed.isEmpty() ? null : trimmed;
    }

    private boolean isBlank(String value) {
        return value == null || value.isBlank();
    }
}
