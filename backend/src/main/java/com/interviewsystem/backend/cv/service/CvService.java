package com.interviewsystem.backend.cv.service;

import com.interviewsystem.backend.aiintegration.FastApiClient;
import com.interviewsystem.backend.common.exception.AppException;
import com.interviewsystem.backend.common.exception.ErrorCode;
import com.interviewsystem.backend.common.security.SecurityUtils;
import com.interviewsystem.backend.common.storage.FileStorageService;
import com.interviewsystem.backend.cv.dto.CvResponse;
import com.interviewsystem.backend.cv.entity.Cv;
import com.interviewsystem.backend.cv.repository.CvRepository;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.support.TransactionTemplate;
import org.springframework.web.multipart.MultipartFile;
import tools.jackson.core.JacksonException;
import tools.jackson.core.type.TypeReference;
import tools.jackson.databind.ObjectMapper;

import java.io.IOException;
import java.nio.file.Files;
import java.util.List;
import java.util.Map;

@Slf4j
@Service
public class CvService {

    private static final TypeReference<Map<String, Object>> MAP_TYPE_REF = new TypeReference<>() {};

    private final CvRepository cvRepository;
    private final FileStorageService fileStorageService;
    private final FastApiClient fastApiClient;
    private final ObjectMapper objectMapper;
    private final TransactionTemplate transactionTemplate;

    public CvService(
            CvRepository cvRepository,
            FileStorageService fileStorageService,
            FastApiClient fastApiClient,
            ObjectMapper objectMapper,
            TransactionTemplate transactionTemplate
    ) {
        this.cvRepository = cvRepository;
        this.fileStorageService = fileStorageService;
        this.fastApiClient = fastApiClient;
        this.objectMapper = objectMapper;
        this.transactionTemplate = transactionTemplate;
    }

    public CvResponse uploadCv(MultipartFile file) {
        Long currentUserId = SecurityUtils.currentUserId();
        FileStorageService.StoredFile stored = fileStorageService.storeCv(file);

        byte[] fileBytes;
        try {
            fileBytes = Files.readAllBytes(fileStorageService.resolvePath(stored.relativePath()));
        } catch (IOException ex) {
            fileStorageService.deleteQuietly(stored.relativePath());
            throw new AppException(ErrorCode.INTERNAL_ERROR, "Failed to read stored CV file", ex);
        }

        Cv initialCv = transactionTemplate.execute(status -> {
            Cv entity = Cv.builder()
                    .userId(currentUserId)
                    .fileName(stored.originalFilename())
                    .filePath(stored.relativePath())
                    .fileSize(stored.sizeBytes())
                    .mimeType(stored.mimeType())
                    .parseStatus("PENDING")
                    .build();
            return cvRepository.save(entity);
        });

        if (initialCv == null) {
            throw new AppException(ErrorCode.INTERNAL_ERROR, "Failed to persist CV metadata");
        }

        try {
            Map<String, Object> envelope = fastApiClient.parseCv(fileBytes, stored.originalFilename(), null);
            Map<String, Object> parsedData = fastApiClient.extractData(envelope);
            String parsedJson = objectMapper.writeValueAsString(parsedData);
            String rawText = extractRawText(parsedData);

            Cv updated = transactionTemplate.execute(status -> {
                Cv managed = cvRepository.findById(initialCv.getId())
                        .orElseThrow(() -> new AppException(ErrorCode.RESOURCE_NOT_FOUND, "CV not found"));
                managed.setRawText(rawText);
                managed.setParsedProfile(parsedJson);
                managed.setParseStatus("PARSED");
                return cvRepository.save(managed);
            });
            return toResponse(updated != null ? updated : initialCv, parsedData);
        } catch (AppException | JacksonException ex) {
            log.warn("CV parsing failed for cvId={}: {}", initialCv.getId(), ex.getMessage());
            Cv failed = transactionTemplate.execute(status -> {
                Cv managed = cvRepository.findById(initialCv.getId())
                        .orElseThrow(() -> new AppException(ErrorCode.RESOURCE_NOT_FOUND, "CV not found"));
                managed.setParseStatus("FAILED");
                return cvRepository.save(managed);
            });
            return toResponse(failed != null ? failed : initialCv, null);
        }
    }

    @Transactional(readOnly = true)
    public List<CvResponse> listMyCvs() {
        Long currentUserId = SecurityUtils.currentUserId();
        return cvRepository.findByUserIdOrderByCreatedAtDesc(currentUserId)
                .stream()
                .map(this::toResponse)
                .toList();
    }

    @Transactional(readOnly = true)
    public CvResponse getCv(Long cvId) {
        Cv cv = findByIdOrThrow(cvId);
        SecurityUtils.assertOwnerOrAdmin(cv.getUserId());
        return toResponse(cv);
    }

    @Transactional
    public void deleteCv(Long cvId) {
        Cv cv = findByIdOrThrow(cvId);
        SecurityUtils.assertOwnerOrAdmin(cv.getUserId());
        String filePath = cv.getFilePath();
        cvRepository.delete(cv);
        fileStorageService.deleteQuietly(filePath);
    }

    public Cv findByIdOrThrow(Long cvId) {
        return cvRepository.findById(cvId)
                .orElseThrow(() -> new AppException(ErrorCode.RESOURCE_NOT_FOUND, "CV not found"));
    }

    private CvResponse toResponse(Cv cv) {
        return toResponse(cv, deserializeProfile(cv.getParsedProfile()));
    }

    private CvResponse toResponse(Cv cv, Map<String, Object> parsedProfile) {
        return new CvResponse(
                cv.getId(),
                cv.getUserId(),
                cv.getFileName(),
                cv.getFileSize(),
                cv.getMimeType(),
                cv.getParseStatus(),
                parsedProfile,
                cv.getCreatedAt(),
                cv.getUpdatedAt()
        );
    }

    private Map<String, Object> deserializeProfile(String json) {
        if (json == null || json.isBlank()) {
            return null;
        }
        try {
            return objectMapper.readValue(json, MAP_TYPE_REF);
        } catch (JacksonException ex) {
            log.warn("Failed to deserialize parsed_profile JSON: {}", ex.getMessage());
            return null;
        }
    }

    private String extractRawText(Map<String, Object> parsedData) {
        if (parsedData == null) {
            return null;
        }
        Object rawText = parsedData.get("raw_text");
        if (rawText instanceof String text && !text.isBlank()) {
            return text;
        }
        return null;
    }
}
