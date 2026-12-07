package com.interviewsystem.backend.config;

import lombok.Getter;
import lombok.Setter;
import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.context.annotation.Configuration;

import java.util.List;

@Getter
@Setter
@Configuration
@ConfigurationProperties(prefix = "app")
public class AppProperties {

    private Cors cors = new Cors();
    private Jwt jwt = new Jwt();
    private Ai ai = new Ai();
    private Storage storage = new Storage();

    @Getter
    @Setter
    public static class Cors {
        private List<String> allowedOrigins = List.of("http://localhost:3000");
    }

    @Getter
    @Setter
    public static class Jwt {
        private String secret;
        private long accessTokenExpirationMs = 3600000L;
        private long refreshTokenExpirationMs = 604800000L;
    }

    @Getter
    @Setter
    public static class Ai {
        private String baseUrl = "http://localhost:8000";
        private String internalApiKey = "dev-internal-key";
        private int connectTimeoutMs = 5000;
        private int readTimeoutMs = 60000;
    }

    @Getter
    @Setter
    public static class Storage {
        private String rootDir = "../storage";
        private String cvDir = "../storage/cvs";
        private String audioDir = "../storage/audios";
        private long maxCvBytes = 5242880L;
        private long maxAudioBytes = 26214400L;
    }
}
