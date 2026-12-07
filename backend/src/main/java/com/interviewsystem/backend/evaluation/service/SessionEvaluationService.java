package com.interviewsystem.backend.evaluation.service;

import com.interviewsystem.backend.answer.entity.Answer;
import com.interviewsystem.backend.answer.repository.AnswerRepository;
import com.interviewsystem.backend.common.exception.AppException;
import com.interviewsystem.backend.common.exception.ErrorCode;
import com.interviewsystem.backend.common.security.SecurityUtils;
import com.interviewsystem.backend.evaluation.dto.SessionCompleteResponse;
import com.interviewsystem.backend.evaluation.dto.SessionStatusResponse;
import com.interviewsystem.backend.evaluation.repository.EvaluationRepository;
import com.interviewsystem.backend.interview.entity.InterviewSession;
import com.interviewsystem.backend.interview.entity.SessionQuestion;
import com.interviewsystem.backend.interview.repository.InterviewSessionRepository;
import com.interviewsystem.backend.interview.repository.SessionQuestionRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.support.TransactionTemplate;

import java.time.LocalDateTime;
import java.util.List;

@Service
public class SessionEvaluationService {

    private final InterviewSessionRepository interviewSessionRepository;
    private final SessionQuestionRepository sessionQuestionRepository;
    private final AnswerRepository answerRepository;
    private final EvaluationRepository evaluationRepository;
    private final EvaluationAsyncRunner evaluationAsyncRunner;
    private final TransactionTemplate transactionTemplate;

    public SessionEvaluationService(
            InterviewSessionRepository interviewSessionRepository,
            SessionQuestionRepository sessionQuestionRepository,
            AnswerRepository answerRepository,
            EvaluationRepository evaluationRepository,
            EvaluationAsyncRunner evaluationAsyncRunner,
            TransactionTemplate transactionTemplate
    ) {
        this.interviewSessionRepository = interviewSessionRepository;
        this.sessionQuestionRepository = sessionQuestionRepository;
        this.answerRepository = answerRepository;
        this.evaluationRepository = evaluationRepository;
        this.evaluationAsyncRunner = evaluationAsyncRunner;
        this.transactionTemplate = transactionTemplate;
    }

    public SessionCompleteResponse completeSession(Long sessionId) {
        transactionTemplate.executeWithoutResult(status -> {
            InterviewSession session = interviewSessionRepository.findById(sessionId)
                    .orElseThrow(() -> new AppException(ErrorCode.RESOURCE_NOT_FOUND, "Interview session not found"));
            SecurityUtils.assertOwnerOrAdmin(session.getUserId());

            session.setStatus("PROCESSING");
            session.setEndedAt(LocalDateTime.now());
            interviewSessionRepository.save(session);
        });

        evaluationAsyncRunner.evaluateSessionAsync(sessionId);
        return new SessionCompleteResponse(sessionId, "PROCESSING");
    }

    @Transactional(readOnly = true)
    public SessionStatusResponse getSessionStatus(Long sessionId) {
        InterviewSession session = interviewSessionRepository.findById(sessionId)
                .orElseThrow(() -> new AppException(ErrorCode.RESOURCE_NOT_FOUND, "Interview session not found"));
        SecurityUtils.assertOwnerOrAdmin(session.getUserId());

        List<Long> questionIds = sessionQuestionRepository.findBySessionIdOrderBySequenceNumberAsc(sessionId).stream()
                .map(SessionQuestion::getId)
                .toList();

        int totalAnswered = 0;
        int evaluatedCount = 0;

        if (!questionIds.isEmpty()) {
            List<Answer> answers = answerRepository.findBySessionQuestionIdIn(questionIds);
            totalAnswered = answers.size();
            if (!answers.isEmpty()) {
                List<Long> answerIds = answers.stream().map(Answer::getId).toList();
                evaluatedCount = evaluationRepository.findByAnswerIdIn(answerIds).size();
            }
        }

        boolean reportReady = "COMPLETED".equals(session.getStatus());
        return new SessionStatusResponse(
                sessionId,
                session.getStatus(),
                evaluatedCount,
                totalAnswered,
                reportReady
        );
    }
}
