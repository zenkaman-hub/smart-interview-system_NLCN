-- ============================================================================
-- SMART INTERVIEW SYSTEM — MySQL 8.x Schema (Synced with DEC-001 .. DEC-008)
-- ============================================================================
CREATE DATABASE IF NOT EXISTS smart_interview_db
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;

USE smart_interview_db;

-- ============================================================================
-- 1. USERS
-- ============================================================================
CREATE TABLE users (
    user_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(150) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(30) NOT NULL DEFAULT 'USER',
    status VARCHAR(30) NOT NULL DEFAULT 'ACTIVE',
    target_level VARCHAR(30),
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    INDEX idx_users_role_status (role, status)
) ENGINE=InnoDB;

-- ============================================================================
-- 2. FIELDS (8 IT Fields per taxonomy.v1.json)
-- ============================================================================
CREATE TABLE fields (
    field_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    field_code VARCHAR(64) NOT NULL UNIQUE,
    field_name VARCHAR(150) NOT NULL UNIQUE,
    description TEXT,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- ============================================================================
-- 3. POSITIONS (27 IT Positions per taxonomy.v1.json)
-- ============================================================================
CREATE TABLE positions (
    position_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    field_id BIGINT UNSIGNED NOT NULL,
    position_code VARCHAR(64) NOT NULL UNIQUE,
    position_name VARCHAR(150) NOT NULL,
    description TEXT,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_positions_field
        FOREIGN KEY (field_id) REFERENCES fields(field_id),

    UNIQUE KEY uk_position_field (field_id, position_name)
) ENGINE=InnoDB;

-- ============================================================================
-- 4. TOPICS (58 IT Topics per taxonomy.v1.json)
-- ============================================================================
CREATE TABLE topics (
    topic_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    topic_code VARCHAR(64) NOT NULL UNIQUE,
    topic_name VARCHAR(150) NOT NULL UNIQUE,
    category VARCHAR(64),
    description TEXT,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- ============================================================================
-- 5. INTERVIEW_TOPICS (Position <-> Topic weighting config)
-- ============================================================================
CREATE TABLE interview_topics (
    position_topic_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    position_id BIGINT UNSIGNED NOT NULL,
    topic_id BIGINT UNSIGNED NOT NULL,
    weight DECIMAL(5,2) NOT NULL DEFAULT 1.00,
    min_questions INT NOT NULL DEFAULT 1,
    max_questions INT NOT NULL DEFAULT 10,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_interview_topics_position
        FOREIGN KEY (position_id) REFERENCES positions(position_id),
    CONSTRAINT fk_interview_topics_topic
        FOREIGN KEY (topic_id) REFERENCES topics(topic_id),

    UNIQUE KEY uk_position_topic (position_id, topic_id)
) ENGINE=InnoDB;

-- ============================================================================
-- 6. INTERVIEW_TYPES
-- ============================================================================
CREATE TABLE interview_types (
    interview_type_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    type_code VARCHAR(50) NOT NULL UNIQUE,
    type_name VARCHAR(100) NOT NULL UNIQUE,
    description TEXT,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- ============================================================================
-- 7. INTERVIEW_CONFIGS
-- ============================================================================
CREATE TABLE interview_configs (
    config_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    position_id BIGINT UNSIGNED,
    interview_type_id BIGINT UNSIGNED,
    level VARCHAR(50) NOT NULL DEFAULT 'JUNIOR',
    difficulty VARCHAR(50) NOT NULL DEFAULT 'MEDIUM',
    total_questions INT NOT NULL DEFAULT 5,
    duration_minutes INT NOT NULL DEFAULT 15,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_configs_position
        FOREIGN KEY (position_id) REFERENCES positions(position_id),
    CONSTRAINT fk_configs_type
        FOREIGN KEY (interview_type_id) REFERENCES interview_types(interview_type_id)
) ENGINE=InnoDB;

-- ============================================================================
-- 8. CVS
-- ============================================================================
CREATE TABLE cvs (
    cv_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    user_id BIGINT UNSIGNED NOT NULL,
    file_name VARCHAR(255) NOT NULL,
    file_path VARCHAR(500) NOT NULL,
    file_size BIGINT UNSIGNED NOT NULL DEFAULT 0,
    mime_type VARCHAR(120),
    raw_text LONGTEXT,
    parsed_profile JSON,
    parse_status VARCHAR(30) NOT NULL DEFAULT 'PENDING',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_cvs_user
        FOREIGN KEY (user_id) REFERENCES users(user_id)
        ON DELETE CASCADE,

    INDEX idx_cvs_user (user_id)
) ENGINE=InnoDB;

-- ============================================================================
-- 9. QUESTIONS (Question Bank v1 + Community Contribution per DEC-002, DEC-005)
-- ============================================================================
CREATE TABLE questions (
    question_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    question_code VARCHAR(64) NOT NULL UNIQUE,
    question_text TEXT NOT NULL,
    question_type VARCHAR(50) NOT NULL,
    difficulty VARCHAR(30) NOT NULL,
    applicable_levels JSON,
    cognitive_level VARCHAR(50),
    intent TEXT,
    core_concepts JSON,
    expected_keywords JSON,
    rubric_criteria JSON,
    answer_outline TEXT,
    follow_up_questions JSON,
    quality_score DECIMAL(5,2) NOT NULL DEFAULT 0.00,
    star_count INT NOT NULL DEFAULT 0,
    usage_count INT NOT NULL DEFAULT 0,
    average_score DECIMAL(5,2) NOT NULL DEFAULT 0.00,
    source_type VARCHAR(50) NOT NULL DEFAULT 'MANUAL',
    source_license VARCHAR(100),
    status VARCHAR(30) NOT NULL DEFAULT 'PENDING_REVIEW',
    suggested_metadata JSON,
    confirmed_metadata JSON,
    contributor_id BIGINT UNSIGNED,
    approved_by BIGINT UNSIGNED,
    review_notes TEXT,
    reviewed_at DATETIME,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_questions_contributor
        FOREIGN KEY (contributor_id) REFERENCES users(user_id)
        ON DELETE SET NULL,
    CONSTRAINT fk_questions_approver
        FOREIGN KEY (approved_by) REFERENCES users(user_id)
        ON DELETE SET NULL,

    INDEX idx_questions_status_diff (status, difficulty),
    INDEX idx_questions_type (question_type),
    INDEX idx_questions_contributor (contributor_id)
) ENGINE=InnoDB;

-- ============================================================================
-- 10. QUESTION_POSITIONS (N-N per Question Schema v1)
-- ============================================================================
CREATE TABLE question_positions (
    question_id BIGINT UNSIGNED NOT NULL,
    position_id BIGINT UNSIGNED NOT NULL,
    PRIMARY KEY (question_id, position_id),

    CONSTRAINT fk_qp_question
        FOREIGN KEY (question_id) REFERENCES questions(question_id)
        ON DELETE CASCADE,
    CONSTRAINT fk_qp_position
        FOREIGN KEY (position_id) REFERENCES positions(position_id)
        ON DELETE CASCADE,

    INDEX idx_qp_position (position_id)
) ENGINE=InnoDB;

-- ============================================================================
-- 11. QUESTION_TOPICS (N-N per Question Schema v1)
-- ============================================================================
CREATE TABLE question_topics (
    question_id BIGINT UNSIGNED NOT NULL,
    topic_id BIGINT UNSIGNED NOT NULL,
    PRIMARY KEY (question_id, topic_id),

    CONSTRAINT fk_qt_question
        FOREIGN KEY (question_id) REFERENCES questions(question_id)
        ON DELETE CASCADE,
    CONSTRAINT fk_qt_topic
        FOREIGN KEY (topic_id) REFERENCES topics(topic_id)
        ON DELETE CASCADE,

    INDEX idx_qt_topic (topic_id)
) ENGINE=InnoDB;

-- ============================================================================
-- 12. QUESTION_MODERATION_LOGS (Audit trail per DEC-005)
-- ============================================================================
CREATE TABLE question_moderation_logs (
    log_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    question_id BIGINT UNSIGNED NOT NULL,
    reviewer_id BIGINT UNSIGNED,
    action VARCHAR(40) NOT NULL,
    previous_status VARCHAR(30),
    new_status VARCHAR(30) NOT NULL,
    notes TEXT,
    duplicate_warning JSON,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_qml_question
        FOREIGN KEY (question_id) REFERENCES questions(question_id)
        ON DELETE CASCADE,
    CONSTRAINT fk_qml_reviewer
        FOREIGN KEY (reviewer_id) REFERENCES users(user_id)
        ON DELETE SET NULL,

    INDEX idx_qml_question (question_id)
) ENGINE=InnoDB;

-- ============================================================================
-- 13. INTERVIEW_SESSIONS (STANDARD + CUSTOM per DEC-008)
-- ============================================================================
CREATE TABLE interview_sessions (
    session_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    user_id BIGINT UNSIGNED NOT NULL,
    cv_id BIGINT UNSIGNED,
    config_id BIGINT UNSIGNED NOT NULL,
    session_mode VARCHAR(30) NOT NULL DEFAULT 'STANDARD',
    title VARCHAR(255),
    jd_text TEXT,
    started_at DATETIME,
    ended_at DATETIME,
    status VARCHAR(30) NOT NULL DEFAULT 'PENDING',
    total_score DECIMAL(5,2),
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_sessions_user
        FOREIGN KEY (user_id) REFERENCES users(user_id),
    CONSTRAINT fk_sessions_cv
        FOREIGN KEY (cv_id) REFERENCES cvs(cv_id)
        ON DELETE SET NULL,
    CONSTRAINT fk_sessions_config
        FOREIGN KEY (config_id) REFERENCES interview_configs(config_id),

    INDEX idx_sessions_user_status (user_id, status),
    INDEX idx_sessions_created (created_at)
) ENGINE=InnoDB;

-- ============================================================================
-- 14. SESSION_TOPIC_DISTRIBUTIONS
-- ============================================================================
CREATE TABLE session_topic_distributions (
    distribution_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    session_id BIGINT UNSIGNED NOT NULL,
    topic_id BIGINT UNSIGNED NOT NULL,
    requested_questions INT NOT NULL,
    final_questions INT NOT NULL,
    llm_reason TEXT,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_distribution_session
        FOREIGN KEY (session_id) REFERENCES interview_sessions(session_id)
        ON DELETE CASCADE,
    CONSTRAINT fk_distribution_topic
        FOREIGN KEY (topic_id) REFERENCES topics(topic_id),

    UNIQUE KEY uk_session_distribution (session_id, topic_id)
) ENGINE=InnoDB;

-- ============================================================================
-- 15. SESSION_QUESTIONS (Snapshot + Follow-up per DEC-007, DEC-008)
-- ============================================================================
CREATE TABLE session_questions (
    session_question_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    session_id BIGINT UNSIGNED NOT NULL,
    question_id BIGINT UNSIGNED,
    parent_session_question_id BIGINT UNSIGNED,
    is_follow_up BOOLEAN NOT NULL DEFAULT FALSE,
    include_in_main_average BOOLEAN NOT NULL DEFAULT TRUE,
    question_text TEXT NOT NULL,
    question_snapshot JSON,
    sequence_number INT NOT NULL,
    source_type VARCHAR(50) NOT NULL,
    relevance_score DECIMAL(5,2),
    difficulty_score DECIMAL(5,2),
    novelty_score DECIMAL(5,2),
    diversity_score DECIMAL(5,2),
    selection_score DECIMAL(5,2),
    selection_reason TEXT,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_session_questions_session
        FOREIGN KEY (session_id) REFERENCES interview_sessions(session_id)
        ON DELETE CASCADE,
    CONSTRAINT fk_session_questions_question
        FOREIGN KEY (question_id) REFERENCES questions(question_id)
        ON DELETE SET NULL,
    CONSTRAINT fk_session_questions_parent
        FOREIGN KEY (parent_session_question_id) REFERENCES session_questions(session_question_id)
        ON DELETE CASCADE,

    UNIQUE KEY uk_session_sequence (session_id, sequence_number),
    INDEX idx_session_questions_question (question_id)
) ENGINE=InnoDB;

-- ============================================================================
-- 16. ANSWERS
-- ============================================================================
CREATE TABLE answers (
    answer_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    session_question_id BIGINT UNSIGNED NOT NULL,
    audio_path VARCHAR(500),
    audio_mime_type VARCHAR(100),
    duration_sec DECIMAL(10,2),
    submitted_text LONGTEXT,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_answers_session_question
        FOREIGN KEY (session_question_id) REFERENCES session_questions(session_question_id)
        ON DELETE CASCADE,

    UNIQUE KEY uk_answer_session_question (session_question_id)
) ENGINE=InnoDB;

-- ============================================================================
-- 17. TRANSCRIPTS
-- ============================================================================
CREATE TABLE transcripts (
    transcript_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    answer_id BIGINT UNSIGNED NOT NULL,
    raw_text LONGTEXT,
    edited_text LONGTEXT,
    language VARCHAR(16),
    confidence DECIMAL(5,4),
    segments_json JSON,
    model_version VARCHAR(100),
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_transcripts_answer
        FOREIGN KEY (answer_id) REFERENCES answers(answer_id)
        ON DELETE CASCADE,

    UNIQUE KEY uk_transcript_answer (answer_id)
) ENGINE=InnoDB;

-- ============================================================================
-- 18. AUDIO_ANALYSIS (Delivery Metrics per DEC-003, DEC-007)
-- ============================================================================
CREATE TABLE audio_analysis (
    audio_analysis_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    answer_id BIGINT UNSIGNED NOT NULL,
    available BOOLEAN NOT NULL DEFAULT FALSE,
    audio_duration_sec DECIMAL(10,2),
    speech_duration_sec DECIMAL(10,2),
    silence_ratio DECIMAL(6,4),
    speaking_rate_wpm DECIMAL(8,2),
    long_pause_count INT DEFAULT 0,
    long_pause_duration_sec DECIMAL(10,2),
    filler_word_count INT DEFAULT 0,
    filler_word_ratio DECIMAL(6,4),
    pitch_mean_hz DECIMAL(10,2),
    pitch_std_hz DECIMAL(10,2),
    rms_mean DECIMAL(10,6),
    rms_std DECIMAL(10,6),
    observations_json JSON,
    raw_metrics_json JSON,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_audio_analysis_answer
        FOREIGN KEY (answer_id) REFERENCES answers(answer_id)
        ON DELETE CASCADE,

    UNIQUE KEY uk_audio_analysis_answer (answer_id)
) ENGINE=InnoDB;

-- ============================================================================
-- 19. EVALUATIONS (3-Block Evaluation per DEC-003, DEC-007 — NO personality_label)
-- ============================================================================
CREATE TABLE evaluations (
    evaluation_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    answer_id BIGINT UNSIGNED NOT NULL,
    gate_decision VARCHAR(30) NOT NULL DEFAULT 'ANSWER',
    gate_reason TEXT,
    content_score DECIMAL(5,2),
    relevance_score DECIMAL(5,2),
    keyword_score DECIMAL(5,2),
    completeness_score DECIMAL(5,2),
    semantic_relevance_score DECIMAL(6,4),
    semantic_relevance_signal VARCHAR(30),
    final_score DECIMAL(5,2),
    is_follow_up BOOLEAN NOT NULL DEFAULT FALSE,
    include_in_main_average BOOLEAN NOT NULL DEFAULT TRUE,
    criteria_scores_json JSON,
    concept_checks_json JSON,
    evidence_json JSON,
    strengths_json JSON,
    improvements_json JSON,
    communication_feedback_json JSON,
    warnings_json JSON,
    model_version VARCHAR(100),
    pipeline_version VARCHAR(100),
    prompt_version VARCHAR(100),
    rubric_version VARCHAR(100),
    evaluated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_evaluations_answer
        FOREIGN KEY (answer_id) REFERENCES answers(answer_id)
        ON DELETE CASCADE,

    UNIQUE KEY uk_evaluation_answer (answer_id)
) ENGINE=InnoDB;

-- ============================================================================
-- 20. SESSION_REPORTS
-- ============================================================================
CREATE TABLE session_reports (
    report_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    session_id BIGINT UNSIGNED NOT NULL,
    main_question_average_score DECIMAL(5,2),
    total_questions_answered INT NOT NULL DEFAULT 0,
    overall_feedback TEXT,
    strengths_json JSON,
    weaknesses_json JSON,
    recommendations_json JSON,
    topic_breakdown_json JSON,
    delivery_summary_json JSON,
    communication_summary TEXT,
    model_version VARCHAR(100),
    pipeline_version VARCHAR(100),
    prompt_version VARCHAR(100),
    generated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_reports_session
        FOREIGN KEY (session_id) REFERENCES interview_sessions(session_id)
        ON DELETE CASCADE,

    UNIQUE KEY uk_report_session (session_id)
) ENGINE=InnoDB;

-- ============================================================================
-- 21. QUESTION_STARS (GitHub-style Star/Unstar toggle per user per question)
-- ============================================================================
CREATE TABLE question_stars (
    star_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    question_id BIGINT UNSIGNED NOT NULL,
    user_id BIGINT UNSIGNED NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_qstars_question
        FOREIGN KEY (question_id) REFERENCES questions(question_id)
        ON DELETE CASCADE,
    CONSTRAINT fk_qstars_user
        FOREIGN KEY (user_id) REFERENCES users(user_id)
        ON DELETE CASCADE,

    UNIQUE KEY uk_qstars_question_user (question_id, user_id),
    INDEX idx_qstars_question (question_id)
) ENGINE=InnoDB;

-- ============================================================================
-- 22. QUESTION_COMMENTS (User feedback comments per approved question)
-- ============================================================================
CREATE TABLE question_comments (
    comment_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    question_id BIGINT UNSIGNED NOT NULL,
    user_id BIGINT UNSIGNED NOT NULL,
    content TEXT NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_qcomments_question
        FOREIGN KEY (question_id) REFERENCES questions(question_id)
        ON DELETE CASCADE,
    CONSTRAINT fk_qcomments_user
        FOREIGN KEY (user_id) REFERENCES users(user_id)
        ON DELETE CASCADE,

    INDEX idx_qcomments_question_created (question_id, created_at)
) ENGINE=InnoDB;
