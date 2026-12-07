package com.interviewsystem.backend.auth;

import com.interviewsystem.backend.auth.dto.AuthResponse;
import com.interviewsystem.backend.auth.dto.LoginRequest;
import com.interviewsystem.backend.auth.dto.RefreshTokenRequest;
import com.interviewsystem.backend.auth.dto.RegisterRequest;
import com.interviewsystem.backend.auth.service.AuthService;
import com.interviewsystem.backend.common.exception.AppException;
import com.interviewsystem.backend.common.exception.ErrorCode;
import com.interviewsystem.backend.common.security.JwtService;
import com.interviewsystem.backend.common.security.UserPrincipal;
import com.interviewsystem.backend.user.entity.User;
import com.interviewsystem.backend.user.repository.UserRepository;
import io.jsonwebtoken.Claims;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.security.crypto.password.PasswordEncoder;

import java.util.Optional;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class AuthServiceTest {

    @Mock
    private UserRepository userRepository;

    @Mock
    private PasswordEncoder passwordEncoder;

    @Mock
    private JwtService jwtService;

    private AuthService authService;

    @BeforeEach
    void setUp() {
        authService = new AuthService(userRepository, passwordEncoder, jwtService);
    }

    @Test
    void register_success_savesUserAndReturnsTokens() {
        RegisterRequest request = new RegisterRequest("Nguyen Van A", "  User@Example.com ", "secret123", "JUNIOR");

        when(userRepository.existsByEmail("user@example.com")).thenReturn(false);
        when(passwordEncoder.encode("secret123")).thenReturn("$2a$10$hashed");
        when(userRepository.save(any(User.class))).thenAnswer(invocation -> {
            User u = invocation.getArgument(0);
            u.setId(10L);
            return u;
        });
        when(jwtService.generateAccessToken(10L, "user@example.com", "USER")).thenReturn("access-token");
        when(jwtService.generateRefreshToken(10L, "user@example.com", "USER")).thenReturn("refresh-token");

        AuthResponse response = authService.register(request);

        assertNotNull(response);
        assertEquals("access-token", response.accessToken());
        assertEquals("refresh-token", response.refreshToken());
        assertEquals(10L, response.user().id());
        assertEquals("Nguyen Van A", response.user().fullName());
        assertEquals("user@example.com", response.user().email());
        assertEquals("USER", response.user().role());
        assertEquals("ACTIVE", response.user().status());
        assertEquals("JUNIOR", response.user().targetLevel());

        ArgumentCaptor<User> userCaptor = ArgumentCaptor.forClass(User.class);
        verify(userRepository).save(userCaptor.capture());
        assertEquals("$2a$10$hashed", userCaptor.getValue().getPasswordHash());
    }

    @Test
    void register_duplicateEmail_throwsDuplicateResource() {
        RegisterRequest request = new RegisterRequest("Nguyen Van A", "dup@example.com", "secret123", null);
        when(userRepository.existsByEmail("dup@example.com")).thenReturn(true);

        AppException ex = assertThrows(AppException.class, () -> authService.register(request));

        assertEquals(ErrorCode.DUPLICATE_RESOURCE, ex.getErrorCode());
        verify(userRepository, never()).save(any());
    }

    @Test
    void login_success_returnsTokens() {
        User user = User.builder()
                .id(7L)
                .fullName("Active User")
                .email("active@example.com")
                .passwordHash("$2a$10$encoded")
                .role("USER")
                .status("ACTIVE")
                .build();

        when(userRepository.findByEmail("active@example.com")).thenReturn(Optional.of(user));
        when(passwordEncoder.matches("pass123", "$2a$10$encoded")).thenReturn(true);
        when(jwtService.generateAccessToken(7L, "active@example.com", "USER")).thenReturn("acc-7");
        when(jwtService.generateRefreshToken(7L, "active@example.com", "USER")).thenReturn("ref-7");

        AuthResponse response = authService.login(new LoginRequest("ACTIVE@example.com", "pass123"));

        assertEquals("acc-7", response.accessToken());
        assertEquals("ref-7", response.refreshToken());
        assertEquals(7L, response.user().id());
    }

    @Test
    void login_wrongPassword_throwsUnauthorized() {
        User user = User.builder()
                .id(7L)
                .fullName("Active User")
                .email("active@example.com")
                .passwordHash("$2a$10$encoded")
                .role("USER")
                .status("ACTIVE")
                .build();

        when(userRepository.findByEmail("active@example.com")).thenReturn(Optional.of(user));
        when(passwordEncoder.matches("wrongpass", "$2a$10$encoded")).thenReturn(false);

        AppException ex = assertThrows(
                AppException.class,
                () -> authService.login(new LoginRequest("active@example.com", "wrongpass"))
        );

        assertEquals(ErrorCode.UNAUTHORIZED, ex.getErrorCode());
    }

    @Test
    void login_lockedUser_throwsForbidden() {
        User user = User.builder()
                .id(8L)
                .fullName("Locked User")
                .email("locked@example.com")
                .passwordHash("$2a$10$encoded")
                .role("USER")
                .status("LOCKED")
                .build();

        when(userRepository.findByEmail("locked@example.com")).thenReturn(Optional.of(user));

        AppException ex = assertThrows(
                AppException.class,
                () -> authService.login(new LoginRequest("locked@example.com", "pass123"))
        );

        assertEquals(ErrorCode.FORBIDDEN, ex.getErrorCode());
    }

    @Test
    void refresh_success_returnsFreshTokens() {
        Claims claims = mock(Claims.class);
        User user = User.builder()
                .id(12L)
                .fullName("Refreshed User")
                .email("refresh@example.com")
                .passwordHash("$2a$10$encoded")
                .role("USER")
                .status("ACTIVE")
                .build();

        when(jwtService.parseClaims("valid-refresh")).thenReturn(claims);
        when(jwtService.isTokenType(claims, "REFRESH")).thenReturn(true);
        when(jwtService.toPrincipal(claims)).thenReturn(new UserPrincipal(12L, "refresh@example.com", "USER"));
        when(userRepository.findById(12L)).thenReturn(Optional.of(user));
        when(jwtService.generateAccessToken(12L, "refresh@example.com", "USER")).thenReturn("new-acc");
        when(jwtService.generateRefreshToken(12L, "refresh@example.com", "USER")).thenReturn("new-ref");

        AuthResponse response = authService.refresh(new RefreshTokenRequest("valid-refresh"));

        assertEquals("new-acc", response.accessToken());
        assertEquals("new-ref", response.refreshToken());
        assertEquals(12L, response.user().id());
    }
}
