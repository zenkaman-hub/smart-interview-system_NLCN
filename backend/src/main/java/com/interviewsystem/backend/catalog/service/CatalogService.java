package com.interviewsystem.backend.catalog.service;

import com.interviewsystem.backend.catalog.dto.FieldRequest;
import com.interviewsystem.backend.catalog.dto.FieldResponse;
import com.interviewsystem.backend.catalog.dto.InterviewTopicRequest;
import com.interviewsystem.backend.catalog.dto.InterviewTopicResponse;
import com.interviewsystem.backend.catalog.dto.InterviewTypeRequest;
import com.interviewsystem.backend.catalog.dto.InterviewTypeResponse;
import com.interviewsystem.backend.catalog.dto.PositionRequest;
import com.interviewsystem.backend.catalog.dto.PositionResponse;
import com.interviewsystem.backend.catalog.dto.TopicRequest;
import com.interviewsystem.backend.catalog.dto.TopicResponse;
import com.interviewsystem.backend.catalog.entity.Field;
import com.interviewsystem.backend.catalog.entity.InterviewTopic;
import com.interviewsystem.backend.catalog.entity.InterviewType;
import com.interviewsystem.backend.catalog.entity.Position;
import com.interviewsystem.backend.catalog.entity.Topic;
import com.interviewsystem.backend.catalog.repository.FieldRepository;
import com.interviewsystem.backend.catalog.repository.InterviewTopicRepository;
import com.interviewsystem.backend.catalog.repository.InterviewTypeRepository;
import com.interviewsystem.backend.catalog.repository.PositionRepository;
import com.interviewsystem.backend.catalog.repository.TopicRepository;
import com.interviewsystem.backend.common.exception.AppException;
import com.interviewsystem.backend.common.exception.ErrorCode;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.util.List;

@Service
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class CatalogService {

    private final FieldRepository fieldRepository;
    private final PositionRepository positionRepository;
    private final TopicRepository topicRepository;
    private final InterviewTypeRepository interviewTypeRepository;
    private final InterviewTopicRepository interviewTopicRepository;

    // -------------------------------------------------------------------------
    // Public (Authenticated USER) Catalog Read Operations
    // -------------------------------------------------------------------------

    public List<FieldResponse> listActiveFields() {
        return fieldRepository.findByIsActiveTrueOrderByFieldNameAsc()
                .stream()
                .map(FieldResponse::from)
                .toList();
    }

    public List<PositionResponse> listActivePositions(Long fieldId) {
        List<Position> positions = (fieldId != null)
                ? positionRepository.findActiveByFieldId(fieldId)
                : positionRepository.findActiveWithField();
        return positions.stream()
                .map(PositionResponse::from)
                .toList();
    }

    public List<TopicResponse> listActiveTopics(Long positionId) {
        List<Topic> topics = (positionId != null)
                ? topicRepository.findActiveByPositionId(positionId)
                : topicRepository.findByIsActiveTrueOrderByTopicNameAsc();
        return topics.stream()
                .map(TopicResponse::from)
                .toList();
    }

    public List<InterviewTypeResponse> listActiveInterviewTypes() {
        return interviewTypeRepository.findByIsActiveTrueOrderByTypeNameAsc()
                .stream()
                .map(InterviewTypeResponse::from)
                .toList();
    }

    // -------------------------------------------------------------------------
    // Admin CRUD: Fields
    // -------------------------------------------------------------------------

    public List<FieldResponse> listAllFields() {
        return fieldRepository.findAllByOrderByFieldNameAsc()
                .stream()
                .map(FieldResponse::from)
                .toList();
    }

    @Transactional
    public FieldResponse createField(FieldRequest req) {
        String code = normalizeCode(req.fieldCode());
        String name = req.fieldName().trim();
        if (fieldRepository.existsByFieldCode(code)) {
            throw new AppException(ErrorCode.DUPLICATE_RESOURCE, "Field code already exists: " + code);
        }
        if (fieldRepository.existsByFieldName(name)) {
            throw new AppException(ErrorCode.DUPLICATE_RESOURCE, "Field name already exists: " + name);
        }

        Field field = new Field();
        field.setFieldCode(code);
        field.setFieldName(name);
        field.setDescription(trimToNull(req.description()));
        field.setIsActive(req.isActive() != null ? req.isActive() : true);
        return FieldResponse.from(fieldRepository.save(field));
    }

    @Transactional
    public FieldResponse updateField(Long id, FieldRequest req) {
        Field field = fieldRepository.findById(id)
                .orElseThrow(() -> new AppException(ErrorCode.RESOURCE_NOT_FOUND, "Field not found: " + id));

        String code = normalizeCode(req.fieldCode());
        String name = req.fieldName().trim();
        if (!code.equals(field.getFieldCode()) && fieldRepository.existsByFieldCode(code)) {
            throw new AppException(ErrorCode.DUPLICATE_RESOURCE, "Field code already exists: " + code);
        }
        if (!name.equals(field.getFieldName()) && fieldRepository.existsByFieldName(name)) {
            throw new AppException(ErrorCode.DUPLICATE_RESOURCE, "Field name already exists: " + name);
        }

        field.setFieldCode(code);
        field.setFieldName(name);
        field.setDescription(trimToNull(req.description()));
        if (req.isActive() != null) {
            field.setIsActive(req.isActive());
        }
        return FieldResponse.from(fieldRepository.save(field));
    }

    @Transactional
    public void deleteField(Long id) {
        Field field = fieldRepository.findById(id)
                .orElseThrow(() -> new AppException(ErrorCode.RESOURCE_NOT_FOUND, "Field not found: " + id));
        fieldRepository.delete(field);
    }

    // -------------------------------------------------------------------------
    // Admin CRUD: Positions
    // -------------------------------------------------------------------------

    public List<PositionResponse> listAllPositions(Long fieldId) {
        List<Position> positions = (fieldId != null)
                ? positionRepository.findAllByFieldIdWithField(fieldId)
                : positionRepository.findAllWithField();
        return positions.stream()
                .map(PositionResponse::from)
                .toList();
    }

    @Transactional
    public PositionResponse createPosition(PositionRequest req) {
        Field field = fieldRepository.findById(req.fieldId())
                .orElseThrow(() -> new AppException(ErrorCode.RESOURCE_NOT_FOUND, "Field not found: " + req.fieldId()));

        String code = normalizeCode(req.positionCode());
        String name = req.positionName().trim();
        if (positionRepository.existsByPositionCode(code)) {
            throw new AppException(ErrorCode.DUPLICATE_RESOURCE, "Position code already exists: " + code);
        }
        if (positionRepository.existsByFieldIdAndPositionName(field.getId(), name)) {
            throw new AppException(ErrorCode.DUPLICATE_RESOURCE, "Position already exists in this field: " + name);
        }

        Position position = new Position();
        position.setField(field);
        position.setPositionCode(code);
        position.setPositionName(name);
        position.setDescription(trimToNull(req.description()));
        position.setIsActive(req.isActive() != null ? req.isActive() : true);
        return PositionResponse.from(positionRepository.save(position));
    }

    @Transactional
    public PositionResponse updatePosition(Long id, PositionRequest req) {
        Position position = positionRepository.findById(id)
                .orElseThrow(() -> new AppException(ErrorCode.RESOURCE_NOT_FOUND, "Position not found: " + id));
        Field field = fieldRepository.findById(req.fieldId())
                .orElseThrow(() -> new AppException(ErrorCode.RESOURCE_NOT_FOUND, "Field not found: " + req.fieldId()));

        String code = normalizeCode(req.positionCode());
        String name = req.positionName().trim();
        if (!code.equals(position.getPositionCode()) && positionRepository.existsByPositionCode(code)) {
            throw new AppException(ErrorCode.DUPLICATE_RESOURCE, "Position code already exists: " + code);
        }
        boolean fieldOrNameChanged = !field.getId().equals(position.getField().getId())
                || !name.equals(position.getPositionName());
        if (fieldOrNameChanged && positionRepository.existsByFieldIdAndPositionName(field.getId(), name)) {
            throw new AppException(ErrorCode.DUPLICATE_RESOURCE, "Position already exists in this field: " + name);
        }

        position.setField(field);
        position.setPositionCode(code);
        position.setPositionName(name);
        position.setDescription(trimToNull(req.description()));
        if (req.isActive() != null) {
            position.setIsActive(req.isActive());
        }
        return PositionResponse.from(positionRepository.save(position));
    }

    @Transactional
    public void deletePosition(Long id) {
        Position position = positionRepository.findById(id)
                .orElseThrow(() -> new AppException(ErrorCode.RESOURCE_NOT_FOUND, "Position not found: " + id));
        positionRepository.delete(position);
    }

    // -------------------------------------------------------------------------
    // Admin CRUD: Topics
    // -------------------------------------------------------------------------

    public List<TopicResponse> listAllTopics() {
        return topicRepository.findAllByOrderByTopicNameAsc()
                .stream()
                .map(TopicResponse::from)
                .toList();
    }

    @Transactional
    public TopicResponse createTopic(TopicRequest req) {
        String code = normalizeCode(req.topicCode());
        String name = req.topicName().trim();
        if (topicRepository.existsByTopicCode(code)) {
            throw new AppException(ErrorCode.DUPLICATE_RESOURCE, "Topic code already exists: " + code);
        }
        if (topicRepository.existsByTopicName(name)) {
            throw new AppException(ErrorCode.DUPLICATE_RESOURCE, "Topic name already exists: " + name);
        }

        Topic topic = new Topic();
        topic.setTopicCode(code);
        topic.setTopicName(name);
        topic.setCategory(trimToNull(req.category()));
        topic.setDescription(trimToNull(req.description()));
        topic.setIsActive(req.isActive() != null ? req.isActive() : true);
        return TopicResponse.from(topicRepository.save(topic));
    }

    @Transactional
    public TopicResponse updateTopic(Long id, TopicRequest req) {
        Topic topic = topicRepository.findById(id)
                .orElseThrow(() -> new AppException(ErrorCode.RESOURCE_NOT_FOUND, "Topic not found: " + id));

        String code = normalizeCode(req.topicCode());
        String name = req.topicName().trim();
        if (!code.equals(topic.getTopicCode()) && topicRepository.existsByTopicCode(code)) {
            throw new AppException(ErrorCode.DUPLICATE_RESOURCE, "Topic code already exists: " + code);
        }
        if (!name.equals(topic.getTopicName()) && topicRepository.existsByTopicName(name)) {
            throw new AppException(ErrorCode.DUPLICATE_RESOURCE, "Topic name already exists: " + name);
        }

        topic.setTopicCode(code);
        topic.setTopicName(name);
        topic.setCategory(trimToNull(req.category()));
        topic.setDescription(trimToNull(req.description()));
        if (req.isActive() != null) {
            topic.setIsActive(req.isActive());
        }
        return TopicResponse.from(topicRepository.save(topic));
    }

    @Transactional
    public void deleteTopic(Long id) {
        Topic topic = topicRepository.findById(id)
                .orElseThrow(() -> new AppException(ErrorCode.RESOURCE_NOT_FOUND, "Topic not found: " + id));
        topicRepository.delete(topic);
    }

    // -------------------------------------------------------------------------
    // Admin CRUD: Interview Types
    // -------------------------------------------------------------------------

    public List<InterviewTypeResponse> listAllInterviewTypes() {
        return interviewTypeRepository.findAllByOrderByTypeNameAsc()
                .stream()
                .map(InterviewTypeResponse::from)
                .toList();
    }

    @Transactional
    public InterviewTypeResponse createInterviewType(InterviewTypeRequest req) {
        String code = normalizeCode(req.typeCode());
        String name = req.typeName().trim();
        if (interviewTypeRepository.existsByTypeCode(code)) {
            throw new AppException(ErrorCode.DUPLICATE_RESOURCE, "Interview type code already exists: " + code);
        }
        if (interviewTypeRepository.existsByTypeName(name)) {
            throw new AppException(ErrorCode.DUPLICATE_RESOURCE, "Interview type name already exists: " + name);
        }

        InterviewType type = new InterviewType();
        type.setTypeCode(code);
        type.setTypeName(name);
        type.setDescription(trimToNull(req.description()));
        type.setIsActive(req.isActive() != null ? req.isActive() : true);
        return InterviewTypeResponse.from(interviewTypeRepository.save(type));
    }

    @Transactional
    public InterviewTypeResponse updateInterviewType(Long id, InterviewTypeRequest req) {
        InterviewType type = interviewTypeRepository.findById(id)
                .orElseThrow(() -> new AppException(ErrorCode.RESOURCE_NOT_FOUND, "Interview type not found: " + id));

        String code = normalizeCode(req.typeCode());
        String name = req.typeName().trim();
        if (!code.equals(type.getTypeCode()) && interviewTypeRepository.existsByTypeCode(code)) {
            throw new AppException(ErrorCode.DUPLICATE_RESOURCE, "Interview type code already exists: " + code);
        }
        if (!name.equals(type.getTypeName()) && interviewTypeRepository.existsByTypeName(name)) {
            throw new AppException(ErrorCode.DUPLICATE_RESOURCE, "Interview type name already exists: " + name);
        }

        type.setTypeCode(code);
        type.setTypeName(name);
        type.setDescription(trimToNull(req.description()));
        if (req.isActive() != null) {
            type.setIsActive(req.isActive());
        }
        return InterviewTypeResponse.from(interviewTypeRepository.save(type));
    }

    @Transactional
    public void deleteInterviewType(Long id) {
        InterviewType type = interviewTypeRepository.findById(id)
                .orElseThrow(() -> new AppException(ErrorCode.RESOURCE_NOT_FOUND, "Interview type not found: " + id));
        interviewTypeRepository.delete(type);
    }

    // -------------------------------------------------------------------------
    // Admin CRUD: Interview Topics (Position <-> Topic weighting)
    // -------------------------------------------------------------------------

    public List<InterviewTopicResponse> listInterviewTopics(Long positionId) {
        List<InterviewTopic> items = (positionId != null)
                ? interviewTopicRepository.findByPositionIdWithRelations(positionId)
                : interviewTopicRepository.findAllWithRelations();
        return items.stream()
                .map(InterviewTopicResponse::from)
                .toList();
    }

    @Transactional
    public InterviewTopicResponse createInterviewTopic(InterviewTopicRequest req) {
        Position position = positionRepository.findById(req.positionId())
                .orElseThrow(() -> new AppException(ErrorCode.RESOURCE_NOT_FOUND, "Position not found: " + req.positionId()));
        Topic topic = topicRepository.findById(req.topicId())
                .orElseThrow(() -> new AppException(ErrorCode.RESOURCE_NOT_FOUND, "Topic not found: " + req.topicId()));

        if (interviewTopicRepository.existsByPositionIdAndTopicId(position.getId(), topic.getId())) {
            throw new AppException(ErrorCode.DUPLICATE_RESOURCE, "InterviewTopic mapping already exists for position and topic");
        }

        int minQ = req.minQuestions() != null ? req.minQuestions() : 1;
        int maxQ = req.maxQuestions() != null ? req.maxQuestions() : 10;
        if (minQ > maxQ) {
            throw new AppException(ErrorCode.VALIDATION_ERROR, "minQuestions cannot exceed maxQuestions");
        }

        InterviewTopic entity = new InterviewTopic();
        entity.setPosition(position);
        entity.setTopic(topic);
        entity.setWeight(req.weight() != null ? req.weight() : BigDecimal.ONE);
        entity.setMinQuestions(minQ);
        entity.setMaxQuestions(maxQ);
        entity.setIsActive(req.isActive() != null ? req.isActive() : true);
        return InterviewTopicResponse.from(interviewTopicRepository.save(entity));
    }

    @Transactional
    public InterviewTopicResponse updateInterviewTopic(Long id, InterviewTopicRequest req) {
        InterviewTopic entity = interviewTopicRepository.findById(id)
                .orElseThrow(() -> new AppException(ErrorCode.RESOURCE_NOT_FOUND, "InterviewTopic not found: " + id));
        Position position = positionRepository.findById(req.positionId())
                .orElseThrow(() -> new AppException(ErrorCode.RESOURCE_NOT_FOUND, "Position not found: " + req.positionId()));
        Topic topic = topicRepository.findById(req.topicId())
                .orElseThrow(() -> new AppException(ErrorCode.RESOURCE_NOT_FOUND, "Topic not found: " + req.topicId()));

        boolean pairChanged = !position.getId().equals(entity.getPosition().getId())
                || !topic.getId().equals(entity.getTopic().getId());
        if (pairChanged && interviewTopicRepository.existsByPositionIdAndTopicId(position.getId(), topic.getId())) {
            throw new AppException(ErrorCode.DUPLICATE_RESOURCE, "InterviewTopic mapping already exists for position and topic");
        }

        int minQ = req.minQuestions() != null ? req.minQuestions() : entity.getMinQuestions();
        int maxQ = req.maxQuestions() != null ? req.maxQuestions() : entity.getMaxQuestions();
        if (minQ > maxQ) {
            throw new AppException(ErrorCode.VALIDATION_ERROR, "minQuestions cannot exceed maxQuestions");
        }

        entity.setPosition(position);
        entity.setTopic(topic);
        if (req.weight() != null) {
            entity.setWeight(req.weight());
        }
        entity.setMinQuestions(minQ);
        entity.setMaxQuestions(maxQ);
        if (req.isActive() != null) {
            entity.setIsActive(req.isActive());
        }
        return InterviewTopicResponse.from(interviewTopicRepository.save(entity));
    }

    @Transactional
    public void deleteInterviewTopic(Long id) {
        InterviewTopic entity = interviewTopicRepository.findById(id)
                .orElseThrow(() -> new AppException(ErrorCode.RESOURCE_NOT_FOUND, "InterviewTopic not found: " + id));
        interviewTopicRepository.delete(entity);
    }

    private String normalizeCode(String code) {
        return code.trim().toUpperCase();
    }

    private String trimToNull(String value) {
        if (value == null) {
            return null;
        }
        String trimmed = value.trim();
        return trimmed.isEmpty() ? null : trimmed;
    }
}
