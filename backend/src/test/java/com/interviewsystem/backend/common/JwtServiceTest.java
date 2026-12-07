package com.interviewsystem.backend.common;

import com.interviewsystem.backend.common.security.JwtService;
import com.interviewsystem.backend.common.security.UserPrincipal;
import com.interviewsystem.backend.config.AppProperties;
import io.jsonwebtoken.Claims;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

class JwtServiceTest {

    @Test
    void shouldGenerateAndParseAccessAndRefreshTokens() {
        AppProperties props = new AppProperties();
        props.getJwt().setSecret("test-secret-key-with-at-least-32-characters-for-hs256");
        props.getJwt().setAccessTokenExpirationMs(60_000L);
        props.getJwt().setRefreshTokenExpirationMs(300_000L);

        JwtService jwtService = new JwtService(props);

        String accessToken = jwtService.generateAccessToken(42L, "user@example.com", "USER");
        Claims accessClaims = jwtService.parseClaims(accessToken);
        UserPrincipal principal = jwtService.toPrincipal(accessClaims);

        assertTrue(jwtService.isTokenType(accessClaims, "ACCESS"));
        assertFalse(jwtService.isTokenType(accessClaims, "REFRESH"));
        assertEquals(42L, principal.userId());
        assertEquals("user@example.com", principal.email());
        assertEquals("USER", principal.role());
        assertFalse(principal.isAdmin());

        String refreshToken = jwtService.generateRefreshToken(1L, "admin@example.com", "ADMIN");
        Claims refreshClaims = jwtService.parseClaims(refreshToken);
        assertTrue(jwtService.isTokenType(refreshClaims, "REFRESH"));
        assertTrue(jwtService.toPrincipal(refreshClaims).isAdmin());
    }
}
