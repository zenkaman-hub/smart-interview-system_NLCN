package com.interviewsystem.backend.selector.service;

import com.interviewsystem.backend.catalog.entity.InterviewTopic;
import com.interviewsystem.backend.catalog.entity.InterviewType;
import com.interviewsystem.backend.catalog.entity.Position;
import com.interviewsystem.backend.catalog.entity.Topic;
import com.interviewsystem.backend.catalog.repository.InterviewTopicRepository;
import com.interviewsystem.backend.catalog.repository.InterviewTypeRepository;
import com.interviewsystem.backend.catalog.repository.PositionRepository;
import com.interviewsystem.backend.catalog.repository.TopicRepository;
import com.interviewsystem.backend.common.exception.AppException;
import com.interviewsystem.backend.common.exception.ErrorCode;
import com.interviewsystem.backend.common.security.SecurityUtils;
import com.interviewsystem.backend.cv.entity.Cv;
import com.interviewsystem.backend.cv.repository.CvRepository;
import com.interviewsystem.backend.interview.dto.CreateSessionRequest;
import com.interviewsystem.backend.interview.entity.InterviewSession;
import com.interviewsystem.backend.interview.entity.SessionQuestion;
import com.interviewsystem.backend.interview.repository.InterviewSessionRepository;
import com.interviewsystem.backend.interview.repository.SessionQuestionRepository;
import com.interviewsystem.backend.question.entity.Question;
import com.interviewsystem.backend.question.repository.QuestionRepository;
import com.interviewsystem.backend.selector.dto.SelectorCandidateRecord;
import com.interviewsystem.backend.selector.dto.SelectorContext;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;
import tools.jackson.core.JacksonException;
import tools.jackson.core.type.TypeReference;
import tools.jackson.databind.ObjectMapper;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

@Slf4j
@Component
@RequiredArgsConstructor
public class SelectorDataLoader {

    private static final String STATUS_APPROVED = "APPROVED";
    private static final TypeReference<Map<String, Object>> MAP_TYPE = new TypeReference<>() {};

    private final PositionRepository positionRepository;
    private final InterviewTypeRepository interviewTypeRepository;
    private final TopicRepository topicRepository;
    private final InterviewTopicRepository interviewTopicRepository;
    private final CvRepository cvRepository;
    private final QuestionRepository questionRepository;
    private final InterviewSessionRepository interviewSessionRepository;
    private final SessionQuestionRepository sessionQuestionRepository;
    private final ObjectMapper objectMapper;

    @Transactional(readOnly = true)
    public SelectorContext loadContext(Long userId, CreateSessionRequest request) {
        Position position = positionRepository.findById(request.positionId())
                .orElseThrow(() -> new AppException(ErrorCode.RESOURCE_NOT_FOUND, "Position not found"));

        InterviewType interviewType = interviewTypeRepository.findById(request.interviewTypeId())
                .orElseThrow(() -> new AppException(ErrorCode.RESOURCE_NOT_FOUND, "Interview type not found"));

        List<InterviewTopic> positionTopics = interviewTopicRepository.findByPositionIdWithRelations(position.getId());

        List<Topic> requestedTopics = new ArrayList<>();
        if (request.topicIds() != null && !request.topicIds().isEmpty()) {
            List<Topic> found = topicRepository.findAllById(request.topicIds());
            requestedTopics.addAll(found);
        }

        Map<String, Topic> topicByCode = new LinkedHashMap<>();
        for (InterviewTopic it : positionTopics) {
            if (it.getTopic() != null && it.getTopic().getTopicCode() != null) {
                topicByCode.put(it.getTopic().getTopicCode(), it.getTopic());
            }
        }
        for (Topic t : requestedTopics) {
            if (t.getTopicCode() != null) {
                topicByCode.put(t.getTopicCode(), t);
            }
        }

        Cv cv = null;
        if (request.cvId() != null) {
            cv = cvRepository.findById(request.cvId())
                    .orElseThrow(() -> new AppException(ErrorCode.RESOURCE_NOT_FOUND, "CV not found"));
            SecurityUtils.assertOwnerOrAdmin(cv.getUserId());
        }

        Specification<Question> approvedSpec = (root, query, cb) -> cb.equal(root.get("status"), STATUS_APPROVED);
        List<Question> approvedQuestions = questionRepository.findAll(approvedSpec);

        Map<Long, String> questionCodeById = new HashMap<>();
        List<SelectorCandidateRecord> candidates = new ArrayList<>(approvedQuestions.size());
        for (Question q : approvedQuestions) {
            if (!STATUS_APPROVED.equalsIgnoreCase(q.getStatus())) {
                continue;
            }
            if (q.getId() != null && q.getQuestionCode() != null) {
                questionCodeById.put(q.getId(), q.getQuestionCode());
            }

            Set<String> fieldCodeSet = new LinkedHashSet<>();
            Set<Long> posIds = new LinkedHashSet<>();
            List<String> posCodes = new ArrayList<>();
            if (q.getPositions() != null) {
                for (Position p : q.getPositions()) {
                    if (p.getId() != null) {
                        posIds.add(p.getId());
                    }
                    if (p.getPositionCode() != null && !p.getPositionCode().isBlank()) {
                        posCodes.add(p.getPositionCode());
                    }
                    if (p.getField() != null && p.getField().getFieldCode() != null) {
                        fieldCodeSet.add(p.getField().getFieldCode());
                    }
                }
            }

            Set<Long> topIds = new LinkedHashSet<>();
            List<String> topCodes = new ArrayList<>();
            List<String> topNames = new ArrayList<>();
            if (q.getTopics() != null) {
                for (Topic t : q.getTopics()) {
                    if (t.getId() != null) {
                        topIds.add(t.getId());
                    }
                    if (t.getTopicCode() != null && !t.getTopicCode().isBlank()) {
                        topCodes.add(t.getTopicCode());
                        topicByCode.putIfAbsent(t.getTopicCode(), t);
                    }
                    if (t.getTopicName() != null && !t.getTopicName().isBlank()) {
                        topNames.add(t.getTopicName());
                    }
                }
            }

            candidates.add(new SelectorCandidateRecord(
                    q,
                    new ArrayList<>(fieldCodeSet),
                    posIds,
                    posCodes,
                    topIds,
                    topCodes,
                    topNames
            ));
        }

        List<String> previouslyAskedCodes = loadPreviouslyAskedQuestionCodes(userId, questionCodeById);

        return new SelectorContext(
                position,
                interviewType,
                requestedTopics,
                positionTopics,
                topicByCode,
                cv,
                candidates,
                previouslyAskedCodes
        );
    }

    private List<String> loadPreviouslyAskedQuestionCodes(Long userId, Map<Long, String> questionCodeById) {
        Set<String> asked = new LinkedHashSet<>();
        List<InterviewSession> recentSessions = interviewSessionRepository.findTop10ByUserIdOrderByCreatedAtDesc(userId);
        if (recentSessions == null || recentSessions.isEmpty()) {
            return List.of();
        }
        for (InterviewSession session : recentSessions) {
            List<SessionQuestion> sqs = sessionQuestionRepository.findBySessionIdOrderBySequenceNumberAsc(session.getId());
            if (sqs == null) {
                continue;
            }
            for (SessionQuestion sq : sqs) {
                if (sq.getQuestionId() != null) {
                    String code = questionCodeById.get(sq.getQuestionId());
                    if (code != null && !code.isBlank()) {
                        asked.add(code);
                        continue;
                    }
                }
                String snapshotCode = extractQuestionCodeFromSnapshot(sq.getQuestionSnapshot());
                if (snapshotCode != null && !snapshotCode.isBlank()) {
                    asked.add(snapshotCode);
                }
            }
        }
        return new ArrayList<>(asked);
    }

    private String extractQuestionCodeFromSnapshot(String snapshotJson) {
        if (snapshotJson == null || snapshotJson.isBlank()) {
            return null;
        }
        try {
            Map<String, Object> map = objectMapper.readValue(snapshotJson, MAP_TYPE);
            Object code = map.get("question_code");
            if (code instanceof String s && !s.isBlank()) {
                return s.trim();
            }
        } catch (JacksonException ex) {
            log.debug("Could not parse question_snapshot for history lookup: {}", ex.getMessage());
        }
        return null;
    }
}
