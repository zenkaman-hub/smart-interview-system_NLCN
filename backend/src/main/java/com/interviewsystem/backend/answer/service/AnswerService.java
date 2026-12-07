package com.interviewsystem.backend.answer.service;

import com.interviewsystem.backend.aiintegration.FastApiClient;
import com.interviewsystem.backend.answer.dto.AnswerSubmitResponse;
import com.interviewsystem.backend.answer.dto.AudioProcessResponse;
import com.interviewsystem.backend.answer.dto.SubmitAnswerRequest;
import com.interviewsystem.backend.answer.entity.Answer;
import com.interviewsystem.backend.answer.entity.AudioAnalysis;
import com.interviewsystem.backend.answer.entity.Transcript;
import com.interviewsystem.backend.answer.repository.AnswerRepository;
import com.interviewsystem.backend.answer.repository.AudioAnalysisRepository;
import com.interviewsystem.backend.answer.repository.TranscriptRepository;
import com.interviewsystem.backend.common.exception.AppException;
import com.interviewsystem.backend.common.exception.ErrorCode;
import com.interviewsystem.backend.common.security.SecurityUtils;
import com.interviewsystem.backend.common.storage.FileStorageService;
import com.interviewsystem.backend.interview.entity.InterviewSession;
import com.interviewsystem.backend.interview.entity.SessionQuestion;
import com.interviewsystem.backend.interview.repository.InterviewSessionRepository;
import com.interviewsystem.backend.interview.repository.SessionQuestionRepository;
import lombok.extern.slf4j.Slf4j;
import org.springframework.core.io.FileSystemResource;
import org.springframework.core.io.Resource;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.support.TransactionTemplate;
import org.springframework.web.multipart.MultipartFile;
import tools.jackson.core.JacksonException;
import tools.jackson.core.type.TypeReference;
import tools.jackson.databind.ObjectMapper;

import java.io.IOException;
import java.math.BigDecimal;
import java.math.RoundingMode;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

@Slf4j
@Service
public class AnswerService {

    private static final TypeReference<Map<String, Object>> MAP_TYPE_REF = new TypeReference<>() {};

    private final InterviewSessionRepository interviewSessionRepository;
    private final SessionQuestionRepository sessionQuestionRepository;
    private final AnswerRepository answerRepository;
    private final TranscriptRepository transcriptRepository;
    private final AudioAnalysisRepository audioAnalysisRepository;
    private final FileStorageService fileStorageService;
    private final FastApiClient fastApiClient;
    private final ObjectMapper objectMapper;
    private final TransactionTemplate transactionTemplate;

    public AnswerService(
            InterviewSessionRepository interviewSessionRepository,
            SessionQuestionRepository sessionQuestionRepository,
            AnswerRepository answerRepository,
            TranscriptRepository transcriptRepository,
            AudioAnalysisRepository audioAnalysisRepository,
            FileStorageService fileStorageService,
            FastApiClient fastApiClient,
            ObjectMapper objectMapper,
            TransactionTemplate transactionTemplate
    ) {
        this.interviewSessionRepository = interviewSessionRepository;
        this.sessionQuestionRepository = sessionQuestionRepository;
        this.answerRepository = answerRepository;
        this.transcriptRepository = transcriptRepository;
        this.audioAnalysisRepository = audioAnalysisRepository;
        this.fileStorageService = fileStorageService;
        this.fastApiClient = fastApiClient;
        this.objectMapper = objectMapper;
        this.transactionTemplate = transactionTemplate;
    }

    public AudioProcessResponse processAudio(Long sessionId, Long sessionQuestionId, MultipartFile file) {
        InterviewSession session = interviewSessionRepository.findById(sessionId)
                .orElseThrow(() -> new AppException(ErrorCode.RESOURCE_NOT_FOUND, "Interview session not found"));
        SecurityUtils.assertOwnerOrAdmin(session.getUserId());

        SessionQuestion sessionQuestion = sessionQuestionRepository.findByIdAndSessionId(sessionQuestionId, sessionId)
                .orElseThrow(() -> new AppException(ErrorCode.RESOURCE_NOT_FOUND, "Session question not found"));

        FileStorageService.StoredFile stored = fileStorageService.storeAudio(file);
        byte[] audioBytes;
        try {
            audioBytes = Files.readAllBytes(fileStorageService.resolvePath(stored.relativePath()));
        } catch (IOException ex) {
            fileStorageService.deleteQuietly(stored.relativePath());
            throw new AppException(ErrorCode.INTERNAL_ERROR, "Failed to read stored audio file", ex);
        }

        String hintKeywords = extractHintKeywords(sessionQuestion.getQuestionSnapshot());

        Map<String, Object> aiData = null;
        String aiWarning = null;
        try {
            Map<String, Object> envelope = fastApiClient.processAudio(
                    audioBytes,
                    stored.originalFilename(),
                    "vi",
                    null,
                    hintKeywords
            );
            aiData = fastApiClient.extractData(envelope);
        } catch (AppException ex) {
            log.warn("AI audio processing unavailable for sessionId={}, sessionQuestionId={}: {}",
                    sessionId, sessionQuestionId, ex.getMessage());
            aiWarning = "AI audio processing unavailable: " + ex.getMessage();
        }

        final Map<String, Object> finalAiData = aiData;
        final String finalAiWarning = aiWarning;
        final String[] previousAudioPathHolder = new String[1];

        AudioProcessResponse response = transactionTemplate.execute(status -> {
            Answer answer = answerRepository.findBySessionQuestionId(sessionQuestionId)
                    .orElseGet(() -> {
                        Answer created = new Answer();
                        created.setSessionQuestionId(sessionQuestionId);
                        return created;
                    });

            if (answer.getAudioPath() != null && !answer.getAudioPath().equals(stored.relativePath())) {
                previousAudioPathHolder[0] = answer.getAudioPath();
            }

            answer.setAudioPath(stored.relativePath());
            answer.setAudioMimeType(stored.mimeType() != null ? stored.mimeType() : "audio/webm");

            if (finalAiData == null) {
                Answer savedAnswer = answerRepository.save(answer);

                AudioAnalysis analysis = audioAnalysisRepository.findByAnswerId(savedAnswer.getId())
                        .orElseGet(() -> {
                            AudioAnalysis created = new AudioAnalysis();
                            created.setAnswerId(savedAnswer.getId());
                            return created;
                        });
                analysis.setAvailable(false);
                audioAnalysisRepository.save(analysis);

                AudioProcessResponse.DeliveryMetricsDto unavailableMetrics = new AudioProcessResponse.DeliveryMetricsDto(
                        false, null, null, null, null, 0, null, 0, null, null, null, null, null, List.of()
                );
                return new AudioProcessResponse(savedAnswer.getId(), null, unavailableMetrics, finalAiWarning);
            }

            BigDecimal audioDurationSec = toBigDecimal(finalAiData.get("audio_duration_sec"), 2);
            String rawTranscript = asString(finalAiData.get("transcript"));
            if (audioDurationSec != null) {
                answer.setDurationSec(audioDurationSec);
            }
            if (rawTranscript != null && (answer.getSubmittedText() == null || answer.getSubmittedText().isBlank())) {
                answer.setSubmittedText(rawTranscript);
            }
            Answer savedAnswer = answerRepository.save(answer);

            Transcript transcript = transcriptRepository.findByAnswerId(savedAnswer.getId())
                    .orElseGet(() -> {
                        Transcript created = new Transcript();
                        created.setAnswerId(savedAnswer.getId());
                        return created;
                    });

            List<Map<String, Object>> segments = asMapList(finalAiData.get("segments"));
            Map<String, Object> meta = asMap(finalAiData.get("meta"));
            String language = asString(finalAiData.get("language"));
            BigDecimal confidence = toBigDecimal(finalAiData.get("confidence"), 4);
            String modelVersion = meta != null ? asString(meta.get("model_version")) : null;

            transcript.setRawText(rawTranscript);
            transcript.setLanguage(language != null ? language : "vi");
            transcript.setConfidence(confidence);
            transcript.setSegmentsJson(toJsonQuietly(segments));
            transcript.setModelVersion(modelVersion);
            Transcript savedTranscript = transcriptRepository.save(transcript);

            AudioAnalysis analysis = audioAnalysisRepository.findByAnswerId(savedAnswer.getId())
                    .orElseGet(() -> {
                        AudioAnalysis created = new AudioAnalysis();
                        created.setAnswerId(savedAnswer.getId());
                        return created;
                    });

            Map<String, Object> fillerWords = asMap(finalAiData.get("filler_words"));
            Map<String, Object> pitchFeatures = asMap(finalAiData.get("pitch_features"));
            Map<String, Object> energyFeatures = asMap(finalAiData.get("energy_features"));

            BigDecimal speechDurationSec = toBigDecimal(finalAiData.get("speech_duration_sec"), 2);
            BigDecimal silenceRatio = toBigDecimal(finalAiData.get("silence_ratio"), 4);
            BigDecimal speakingRateWpm = toBigDecimal(finalAiData.get("speaking_rate_wpm"), 2);
            Integer longPauseCount = toInteger(finalAiData.get("long_pause_count"), 0);
            BigDecimal longPauseDurationSec = toBigDecimal(finalAiData.get("long_pause_duration_sec"), 2);

            Integer fillerWordCount = fillerWords != null
                    ? toInteger(fillerWords.get("total_count"), 0)
                    : toInteger(finalAiData.get("filler_word_count"), 0);
            BigDecimal fillerWordRatio = fillerWords != null
                    ? toBigDecimal(fillerWords.get("filler_ratio"), 4)
                    : toBigDecimal(finalAiData.get("filler_word_ratio"), 4);

            BigDecimal pitchMeanHz = pitchFeatures != null
                    ? toBigDecimal(pitchFeatures.get("mean_hz"), 2)
                    : toBigDecimal(finalAiData.get("pitch_mean_hz"), 2);
            BigDecimal pitchStdHz = pitchFeatures != null
                    ? toBigDecimal(pitchFeatures.get("std_hz"), 2)
                    : toBigDecimal(finalAiData.get("pitch_std_hz"), 2);

            BigDecimal rmsMean = energyFeatures != null
                    ? toBigDecimal(energyFeatures.get("mean_rms"), 6)
                    : toBigDecimal(finalAiData.get("rms_mean"), 6);
            BigDecimal rmsStd = energyFeatures != null
                    ? toBigDecimal(energyFeatures.get("std_rms"), 6)
                    : toBigDecimal(finalAiData.get("rms_std"), 6);

            List<String> observations = asStringList(finalAiData.get("observations"));
            if (observations.isEmpty()) {
                observations = asStringList(finalAiData.get("warnings"));
            }

            boolean available = audioDurationSec != null
                    || speechDurationSec != null
                    || speakingRateWpm != null
                    || silenceRatio != null;

            analysis.setAvailable(available);
            analysis.setAudioDurationSec(audioDurationSec);
            analysis.setSpeechDurationSec(speechDurationSec);
            analysis.setSilenceRatio(silenceRatio);
            analysis.setSpeakingRateWpm(speakingRateWpm);
            analysis.setLongPauseCount(longPauseCount);
            analysis.setLongPauseDurationSec(longPauseDurationSec);
            analysis.setFillerWordCount(fillerWordCount);
            analysis.setFillerWordRatio(fillerWordRatio);
            analysis.setPitchMeanHz(pitchMeanHz);
            analysis.setPitchStdHz(pitchStdHz);
            analysis.setRmsMean(rmsMean);
            analysis.setRmsStd(rmsStd);
            analysis.setObservationsJson(toJsonQuietly(observations));
            analysis.setRawMetricsJson(toJsonQuietly(finalAiData));
            audioAnalysisRepository.save(analysis);

            AudioProcessResponse.TranscriptDto transcriptDto = new AudioProcessResponse.TranscriptDto(
                    savedTranscript.getRawText(),
                    savedTranscript.getEditedText(),
                    savedTranscript.getLanguage(),
                    savedTranscript.getConfidence(),
                    segments,
                    savedTranscript.getModelVersion()
            );

            AudioProcessResponse.DeliveryMetricsDto deliveryDto = new AudioProcessResponse.DeliveryMetricsDto(
                    analysis.getAvailable(),
                    analysis.getAudioDurationSec(),
                    analysis.getSpeechDurationSec(),
                    analysis.getSilenceRatio(),
                    analysis.getSpeakingRateWpm(),
                    analysis.getLongPauseCount(),
                    analysis.getLongPauseDurationSec(),
                    analysis.getFillerWordCount(),
                    analysis.getFillerWordRatio(),
                    analysis.getPitchMeanHz(),
                    analysis.getPitchStdHz(),
                    analysis.getRmsMean(),
                    analysis.getRmsStd(),
                    observations
            );

            return new AudioProcessResponse(savedAnswer.getId(), transcriptDto, deliveryDto, null);
        });

        if (previousAudioPathHolder[0] != null) {
            fileStorageService.deleteQuietly(previousAudioPathHolder[0]);
        }

        if (response == null) {
            throw new AppException(ErrorCode.INTERNAL_ERROR, "Failed to persist audio answer");
        }
        return response;
    }

    @Transactional
    public AnswerSubmitResponse submitAnswer(Long sessionId, Long sessionQuestionId, SubmitAnswerRequest request) {
        InterviewSession session = interviewSessionRepository.findById(sessionId)
                .orElseThrow(() -> new AppException(ErrorCode.RESOURCE_NOT_FOUND, "Interview session not found"));
        SecurityUtils.assertOwnerOrAdmin(session.getUserId());

        sessionQuestionRepository.findByIdAndSessionId(sessionQuestionId, sessionId)
                .orElseThrow(() -> new AppException(ErrorCode.RESOURCE_NOT_FOUND, "Session question not found"));

        Answer answer = answerRepository.findBySessionQuestionId(sessionQuestionId)
                .orElseGet(() -> {
                    Answer created = new Answer();
                    created.setSessionQuestionId(sessionQuestionId);
                    return created;
                });

        answer.setSubmittedText(request.transcriptText());
        if (request.durationSec() != null) {
            answer.setDurationSec(request.durationSec().setScale(2, RoundingMode.HALF_UP));
        }
        Answer savedAnswer = answerRepository.save(answer);

        Transcript transcript = transcriptRepository.findByAnswerId(savedAnswer.getId())
                .orElseGet(() -> {
                    Transcript created = new Transcript();
                    created.setAnswerId(savedAnswer.getId());
                    created.setRawText(request.transcriptText());
                    created.setLanguage("vi");
                    return created;
                });
        transcript.setEditedText(request.transcriptText());
        transcriptRepository.save(transcript);

        return new AnswerSubmitResponse(savedAnswer.getId(), sessionQuestionId, request.transcriptText());
    }

    @Transactional(readOnly = true)
    public AudioStreamResult loadAudio(Long answerId) {
        Answer answer = answerRepository.findById(answerId)
                .orElseThrow(() -> new AppException(ErrorCode.RESOURCE_NOT_FOUND, "Answer not found"));

        SessionQuestion sessionQuestion = sessionQuestionRepository.findById(answer.getSessionQuestionId())
                .orElseThrow(() -> new AppException(ErrorCode.RESOURCE_NOT_FOUND, "Session question not found"));

        InterviewSession session = interviewSessionRepository.findById(sessionQuestion.getSessionId())
                .orElseThrow(() -> new AppException(ErrorCode.RESOURCE_NOT_FOUND, "Interview session not found"));
        SecurityUtils.assertOwnerOrAdmin(session.getUserId());

        if (answer.getAudioPath() == null || answer.getAudioPath().isBlank()) {
            throw new AppException(ErrorCode.RESOURCE_NOT_FOUND, "Audio recording not found for this answer");
        }

        Path audioFile = fileStorageService.resolvePath(answer.getAudioPath());
        if (!Files.exists(audioFile) || !Files.isReadable(audioFile)) {
            throw new AppException(ErrorCode.RESOURCE_NOT_FOUND, "Audio file does not exist on storage");
        }

        MediaType mediaType = resolveMediaType(answer.getAudioMimeType(), audioFile);
        return new AudioStreamResult(
                new FileSystemResource(audioFile),
                mediaType,
                audioFile.getFileName().toString()
        );
    }

    private MediaType resolveMediaType(String storedMimeType, Path path) {
        if (storedMimeType != null && !storedMimeType.isBlank()) {
            try {
                return MediaType.parseMediaType(storedMimeType);
            } catch (IllegalArgumentException ignored) {
            }
        }
        try {
            String probed = Files.probeContentType(path);
            if (probed != null && !probed.isBlank()) {
                return MediaType.parseMediaType(probed);
            }
        } catch (IOException | IllegalArgumentException ignored) {
        }
        return MediaType.APPLICATION_OCTET_STREAM;
    }

    private String extractHintKeywords(String questionSnapshotJson) {
        if (questionSnapshotJson == null || questionSnapshotJson.isBlank()) {
            return null;
        }
        try {
            Map<String, Object> snapshot = objectMapper.readValue(questionSnapshotJson, MAP_TYPE_REF);
            List<String> keywords = asStringList(snapshot.get("expected_keywords"));
            if (keywords.isEmpty()) {
                keywords = asStringList(snapshot.get("expectedKeywords"));
            }
            if (keywords.isEmpty()) {
                return null;
            }
            return keywords.stream()
                    .map(String::trim)
                    .filter(s -> !s.isEmpty())
                    .distinct()
                    .collect(Collectors.joining(", "));
        } catch (JacksonException ex) {
            log.warn("Failed to parse question_snapshot for hint_keywords: {}", ex.getMessage());
            return null;
        }
    }

    private String toJsonQuietly(Object value) {
        if (value == null) {
            return null;
        }
        try {
            return objectMapper.writeValueAsString(value);
        } catch (JacksonException ex) {
            log.warn("Failed to serialize JSON: {}", ex.getMessage());
            return null;
        }
    }

    @SuppressWarnings("unchecked")
    private Map<String, Object> asMap(Object value) {
        if (value instanceof Map<?, ?> map) {
            return (Map<String, Object>) map;
        }
        return null;
    }

    @SuppressWarnings("unchecked")
    private List<Map<String, Object>> asMapList(Object value) {
        if (!(value instanceof List<?> list)) {
            return Collections.emptyList();
        }
        List<Map<String, Object>> result = new ArrayList<>();
        for (Object item : list) {
            if (item instanceof Map<?, ?> map) {
                result.add((Map<String, Object>) map);
            }
        }
        return result;
    }

    private List<String> asStringList(Object value) {
        if (!(value instanceof List<?> list)) {
            return Collections.emptyList();
        }
        List<String> result = new ArrayList<>();
        for (Object item : list) {
            if (item instanceof String s && !s.isBlank()) {
                result.add(s.trim());
            }
        }
        return result;
    }

    private String asString(Object value) {
        if (value instanceof String s) {
            return s;
        }
        return value != null ? String.valueOf(value) : null;
    }

    private BigDecimal toBigDecimal(Object value, int scale) {
        if (value == null) {
            return null;
        }
        try {
            BigDecimal number;
            if (value instanceof BigDecimal bd) {
                number = bd;
            } else if (value instanceof Number n) {
                number = BigDecimal.valueOf(n.doubleValue());
            } else {
                number = new BigDecimal(value.toString().trim());
            }
            return number.setScale(scale, RoundingMode.HALF_UP);
        } catch (NumberFormatException ex) {
            return null;
        }
    }

    private Integer toInteger(Object value, Integer defaultValue) {
        if (value == null) {
            return defaultValue;
        }
        if (value instanceof Number n) {
            return n.intValue();
        }
        try {
            return Integer.parseInt(value.toString().trim());
        } catch (NumberFormatException ex) {
            return defaultValue;
        }
    }

    public record AudioStreamResult(Resource resource, MediaType mediaType, String filename) {
    }
}
