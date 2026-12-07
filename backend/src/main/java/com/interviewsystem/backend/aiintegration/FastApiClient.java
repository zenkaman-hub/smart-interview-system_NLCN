package com.interviewsystem.backend.aiintegration;

import com.interviewsystem.backend.common.exception.AppException;
import com.interviewsystem.backend.common.exception.ErrorCode;
import lombok.extern.slf4j.Slf4j;
import org.slf4j.MDC;
import org.springframework.core.ParameterizedTypeReference;
import org.springframework.core.io.ByteArrayResource;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Service;
import org.springframework.util.LinkedMultiValueMap;
import org.springframework.util.MultiValueMap;
import org.springframework.web.client.ResourceAccessException;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientResponseException;
import org.springframework.web.util.UriComponentsBuilder;

import java.net.SocketTimeoutException;
import java.util.Map;
import java.util.Optional;

@Slf4j
@Service
public class FastApiClient {

    private static final ParameterizedTypeReference<Map<String, Object>> MAP_TYPE =
            new ParameterizedTypeReference<>() {};

    private final RestClient aiRestClient;

    public FastApiClient(RestClient aiRestClient) {
        this.aiRestClient = aiRestClient;
    }

    public Map<String, Object> health() {
        return executeGet("/health");
    }

    public Map<String, Object> createEmbeddings(Map<String, Object> payload) {
        return executePostJson("/api/v1/embeddings", payload);
    }

    public Map<String, Object> syncEmbeddingIndex(Map<String, Object> payload) {
        return executePostJson("/api/v1/embeddings/index/sync", payload);
    }

    public Map<String, Object> checkDuplicates(Map<String, Object> payload) {
        return executePostJson("/api/v1/questions/duplicates", payload);
    }

    public Map<String, Object> suggestMetadata(Map<String, Object> payload) {
        return executePostJson("/api/v1/questions/suggest-metadata", payload);
    }

    public Map<String, Object> scoreCandidates(Map<String, Object> payload) {
        return executePostJson("/api/v1/questions/score-candidates", payload);
    }

    public Map<String, Object> parseCv(byte[] fileBytes, String filename, String model) {
        String uri = UriComponentsBuilder.fromPath("/api/v1/cv/parse")
                .queryParamIfPresent("model", Optional.ofNullable(model).filter(s -> !s.isBlank()))
                .toUriString();
        return executePostMultipart(uri, fileBytes, filename);
    }

    public Map<String, Object> generateCvPersonalization(Map<String, Object> payload) {
        return executePostJson("/api/v1/cv/personalization", payload);
    }

    public Map<String, Object> processAudio(
            byte[] audioBytes,
            String filename,
            String language,
            String initialPrompt,
            String hintKeywords
    ) {
        String uri = UriComponentsBuilder.fromPath("/api/v1/audio/process")
                .queryParamIfPresent("language", Optional.ofNullable(language).filter(s -> !s.isBlank()))
                .queryParamIfPresent("initial_prompt", Optional.ofNullable(initialPrompt).filter(s -> !s.isBlank()))
                .queryParamIfPresent("hint_keywords", Optional.ofNullable(hintKeywords).filter(s -> !s.isBlank()))
                .toUriString();
        return executePostMultipart(uri, audioBytes, filename);
    }

    public Map<String, Object> evaluateAnswer(Map<String, Object> payload) {
        return executePostJson("/api/v1/answers/evaluate", payload);
    }

    public Map<String, Object> generateReportInsights(Map<String, Object> payload) {
        return executePostJson("/api/v1/reports/insights", payload);
    }

    public byte[] synthesizeSpeech(String text, String voice, String rate) {
        Map<String, Object> payload = new java.util.LinkedHashMap<>();
        payload.put("text", text);
        if (voice != null && !voice.isBlank()) {
            payload.put("voice", voice);
        }
        if (rate != null && !rate.isBlank()) {
            payload.put("rate", rate);
        }
        try {
            byte[] audio = aiRestClient.post()
                    .uri("/api/v1/speech/synthesize")
                    .header("X-Correlation-Id", correlationId())
                    .contentType(MediaType.APPLICATION_JSON)
                    .body(payload)
                    .retrieve()
                    .body(byte[].class);
            if (audio == null || audio.length == 0) {
                throw new AppException(ErrorCode.AI_SERVICE_ERROR, "AI TTS returned empty audio");
            }
            return audio;
        } catch (AppException ex) {
            throw ex;
        } catch (Exception ex) {
            throw mapException("/api/v1/speech/synthesize", ex);
        }
    }

    @SuppressWarnings("unchecked")
    public Map<String, Object> extractData(Map<String, Object> envelope) {
        if (envelope == null) {
            throw new AppException(ErrorCode.AI_SERVICE_ERROR, "Empty response from AI service");
        }
        Object data = envelope.get("data");
        if (data instanceof Map<?, ?> map) {
            return (Map<String, Object>) map;
        }
        return envelope;
    }

    private Map<String, Object> executeGet(String uri) {
        try {
            return aiRestClient.get()
                    .uri(uri)
                    .header("X-Correlation-Id", correlationId())
                    .retrieve()
                    .body(MAP_TYPE);
        } catch (Exception ex) {
            throw mapException(uri, ex);
        }
    }

    private Map<String, Object> executePostJson(String uri, Map<String, Object> payload) {
        try {
            return aiRestClient.post()
                    .uri(uri)
                    .header("X-Correlation-Id", correlationId())
                    .contentType(MediaType.APPLICATION_JSON)
                    .body(payload)
                    .retrieve()
                    .body(MAP_TYPE);
        } catch (Exception ex) {
            throw mapException(uri, ex);
        }
    }

    private Map<String, Object> executePostMultipart(String uri, byte[] bytes, String filename) {
        try {
            MultiValueMap<String, Object> body = new LinkedMultiValueMap<>();
            ByteArrayResource resource = new ByteArrayResource(bytes) {
                @Override
                public String getFilename() {
                    return filename != null && !filename.isBlank() ? filename : "upload.bin";
                }
            };
            body.add("file", resource);

            return aiRestClient.post()
                    .uri(uri)
                    .header("X-Correlation-Id", correlationId())
                    .contentType(MediaType.MULTIPART_FORM_DATA)
                    .body(body)
                    .retrieve()
                    .body(MAP_TYPE);
        } catch (Exception ex) {
            throw mapException(uri, ex);
        }
    }

    private AppException mapException(String uri, Exception ex) {
        if (ex instanceof ResourceAccessException rae && rae.getCause() instanceof SocketTimeoutException) {
            log.error("AI service timeout on {}", uri);
            return new AppException(ErrorCode.AI_SERVICE_TIMEOUT, "AI service timed out on " + uri, ex);
        }
        if (ex instanceof RestClientResponseException rce) {
            log.error("AI service HTTP {} on {}: {}", rce.getStatusCode(), uri, rce.getResponseBodyAsString());
            return new AppException(ErrorCode.AI_SERVICE_ERROR, "AI service returned HTTP " + rce.getStatusCode(), ex);
        }
        log.error("AI service call failed on {}: {}", uri, ex.getMessage());
        return new AppException(ErrorCode.AI_SERVICE_ERROR, "Failed to communicate with AI service", ex);
    }

    private String correlationId() {
        String cid = MDC.get("correlationId");
        return cid != null ? cid : "-";
    }
}
