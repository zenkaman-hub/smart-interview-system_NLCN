package com.interviewsystem.backend.interview.service;

import com.interviewsystem.backend.common.exception.AppException;
import com.interviewsystem.backend.common.exception.ErrorCode;
import com.interviewsystem.backend.common.security.SecurityUtils;
import com.interviewsystem.backend.interview.dto.CreateSessionRequest;
import com.interviewsystem.backend.interview.dto.CustomQuestionInput;
import com.interviewsystem.backend.interview.dto.InterviewSessionDetailResponse;
import com.interviewsystem.backend.interview.dto.SessionQuestionItemResponse;
import com.interviewsystem.backend.selector.dto.SelectionResult;
import com.interviewsystem.backend.selector.service.SelectorService;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

import java.util.List;
import java.util.Locale;

@Service
@RequiredArgsConstructor
public class InterviewSessionService {

    private static final String MODE_STANDARD = "STANDARD";
    private static final String MODE_CUSTOM = "CUSTOM";

    private final SelectorService selectorService;
    private final InterviewSessionTxService txService;

    /**
     * Creates a STANDARD or CUSTOM interview session.
     * Deliberately NOT @Transactional so STANDARD mode runs FastAPI selection calls outside DB transactions.
     */
    public InterviewSessionDetailResponse createSession(CreateSessionRequest request) {
        if (request == null) {
            throw new AppException(ErrorCode.VALIDATION_ERROR, "Request body is required");
        }

        Long currentUserId = SecurityUtils.currentUserId();
        String mode = request.sessionMode() == null || request.sessionMode().isBlank()
                ? MODE_STANDARD
                : request.sessionMode().trim().toUpperCase(Locale.ROOT);

        if (MODE_STANDARD.equals(mode)) {
            validateStandardRequest(request);
            SelectionResult selectionResult = selectorService.selectForStandardSession(currentUserId, request);
            return txService.persistStandardSession(currentUserId, request, selectionResult);
        }

        if (MODE_CUSTOM.equals(mode)) {
            validateCustomRequest(request);
            return txService.persistCustomSession(currentUserId, request);
        }

        throw new AppException(ErrorCode.VALIDATION_ERROR, "sessionMode must be STANDARD or CUSTOM");
    }

    public InterviewSessionDetailResponse getSession(Long sessionId) {
        return txService.getSessionDetail(sessionId);
    }

    public InterviewSessionDetailResponse startSession(Long sessionId) {
        return txService.startSession(sessionId);
    }

    public SessionQuestionItemResponse createFollowUp(Long sessionId, Long sessionQuestionId) {
        return txService.createFollowUp(sessionId, sessionQuestionId);
    }

    private void validateStandardRequest(CreateSessionRequest request) {
        if (request.positionId() == null) {
            throw new AppException(ErrorCode.VALIDATION_ERROR, "positionId is required for STANDARD session");
        }
        if (request.interviewTypeId() == null) {
            throw new AppException(ErrorCode.VALIDATION_ERROR, "interviewTypeId is required for STANDARD session");
        }
        if (request.totalQuestions() != null && (request.totalQuestions() < 1 || request.totalQuestions() > 20)) {
            throw new AppException(ErrorCode.VALIDATION_ERROR, "totalQuestions must be between 1 and 20");
        }
    }

    private void validateCustomRequest(CreateSessionRequest request) {
        List<CustomQuestionInput> customQuestions = request.customQuestions();
        if (customQuestions == null || customQuestions.isEmpty()) {
            throw new AppException(
                    ErrorCode.VALIDATION_ERROR,
                    "customQuestions must contain at least 1 question for CUSTOM session"
            );
        }
        if (customQuestions.size() > 20) {
            throw new AppException(
                    ErrorCode.VALIDATION_ERROR,
                    "customQuestions must not exceed 20 questions"
            );
        }
        for (int i = 0; i < customQuestions.size(); i++) {
            CustomQuestionInput item = customQuestions.get(i);
            if (item == null || item.questionText() == null || item.questionText().isBlank()) {
                throw new AppException(
                        ErrorCode.VALIDATION_ERROR,
                        "Question text is required for custom question #" + (i + 1)
                );
            }
        }
    }
}
