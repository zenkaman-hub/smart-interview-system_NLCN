package com.interviewsystem.backend.common.security;

import com.interviewsystem.backend.common.exception.AppException;
import com.interviewsystem.backend.common.exception.ErrorCode;
import org.springframework.security.core.Authentication;
import org.springframework.security.core.context.SecurityContextHolder;

public final class SecurityUtils {

    private SecurityUtils() {
    }

    public static UserPrincipal currentUser() {
        Authentication auth = SecurityContextHolder.getContext().getAuthentication();
        if (auth == null || !(auth.getPrincipal() instanceof UserPrincipal principal)) {
            throw new AppException(ErrorCode.UNAUTHORIZED);
        }
        return principal;
    }

    public static Long currentUserId() {
        return currentUser().userId();
    }

    public static void assertOwnerOrAdmin(Long resourceOwnerId) {
        UserPrincipal current = currentUser();
        if (!current.isAdmin() && !current.userId().equals(resourceOwnerId)) {
            throw new AppException(ErrorCode.FORBIDDEN, "Access denied for this resource");
        }
    }
}
