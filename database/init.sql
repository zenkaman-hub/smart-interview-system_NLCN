CREATE DATABASE IF NOT EXISTS smart_interview_db
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;

USE smart_interview_db;

-- =====================================================
-- 1. USERS
-- =====================================================
CREATE TABLE users (
    user_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(150) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(30) NOT NULL DEFAULT 'USER',
    status VARCHAR(30) NOT NULL DEFAULT 'ACTIVE',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- =====================================================
-- 2. FIELDS
-- =====================================================
CREATE TABLE fields (
    field_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    field_name VARCHAR(150) NOT NULL UNIQUE,
    description TEXT,
    is_active BOOLEAN DEFAULT TRUE,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- =====================================================
-- 3. POSITIONS
-- =====================================================
CREATE TABLE positions (
    position_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    field_id BIGINT UNSIGNED NOT NULL,
    position_name VARCHAR(150) NOT NULL,
    description TEXT,
    is_active BOOLEAN DEFAULT TRUE,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_positions_field
        FOREIGN KEY (field_id) REFERENCES fields(field_id),

    UNIQUE KEY uk_position_field (field_id, position_name)
) ENGINE=InnoDB;

-- =====================================================
-- 4. TOPICS
-- =====================================================
CREATE TABLE topics (
    topic_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    topic_name VARCHAR(150) NOT NULL UNIQUE,
    description TEXT,
    is_active BOOLEAN DEFAULT TRUE,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- =====================================================
-- 5. INTERVIEW_TOPICS
-- =====================================================
CREATE TABLE interview_topics (
    position_topic_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    position_id BIGINT UNSIGNED NOT NULL,
    topic_id BIGINT UNSIGNED NOT NULL,
    weight DECIMAL(5,2) DEFAULT 1.00,
    min_questions INT DEFAULT 1,
    max_questions INT DEFAULT 10,
    is_active BOOLEAN DEFAULT TRUE,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_interview_topics_position
        FOREIGN KEY (position_id) REFERENCES positions(position_id),

    CONSTRAINT fk_interview_topics_topic
        FOREIGN KEY (topic_id) REFERENCES topics(topic_id),

    UNIQUE KEY uk_position_topic (position_id, topic_id)
) ENGINE=InnoDB;

-- =====================================================
-- 6. INTERVIEW_TYPES
-- =====================================================
CREATE TABLE interview_types (
    interview_type_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    type_name VARCHAR(100) NOT NULL UNIQUE,
    description TEXT,
    is_active BOOLEAN DEFAULT TRUE
) ENGINE=InnoDB;

-- =====================================================
-- 7. INTERVIEW_CONFIGS
-- =====================================================
CREATE TABLE interview_configs (
    config_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    position_id BIGINT UNSIGNED NOT NULL,
    interview_type_id BIGINT UNSIGNED NOT NULL,
    level VARCHAR(50) NOT NULL,
    difficulty VARCHAR(50) NOT NULL,
    total_questions INT NOT NULL,
    duration_minutes INT NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_configs_position
        FOREIGN KEY (position_id) REFERENCES positions(position_id),

    CONSTRAINT fk_configs_type
        FOREIGN KEY (interview_type_id) REFERENCES interview_types(interview_type_id)
) ENGINE=InnoDB;

-- =====================================================
-- 8. CVS
-- =====================================================
CREATE TABLE cvs (
    cv_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    user_id BIGINT UNSIGNED NOT NULL,
    file_name VARCHAR(255) NOT NULL,
    file_path VARCHAR(500) NOT NULL,
    raw_text LONGTEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_cvs_user
        FOREIGN KEY (user_id) REFERENCES users(user_id)
        ON DELETE CASCADE
) ENGINE=InnoDB;

-- =====================================================
-- 9. QUESTIONS
-- =====================================================
CREATE TABLE questions (
    question_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    topic_id BIGINT UNSIGNED NOT NULL,
    position_id BIGINT UNSIGNED NOT NULL,
    question_text TEXT NOT NULL,
    question_type VARCHAR(50) NOT NULL,
    difficulty VARCHAR(30) NOT NULL,
    cognitive_level VARCHAR(50),
    core_concepts JSON,
    expected_keywords JSON,
    quality_score DECIMAL(5,2) DEFAULT 0,
    usage_count INT DEFAULT 0,
    average_score DECIMAL(5,2) DEFAULT 0,
    source_type VARCHAR(50) DEFAULT 'MANUAL',
    status VARCHAR(30) DEFAULT 'PENDING',
    created_by BIGINT UNSIGNED,
    approved_by BIGINT UNSIGNED,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_questions_topic
        FOREIGN KEY (topic_id) REFERENCES topics(topic_id),

    CONSTRAINT fk_questions_position
        FOREIGN KEY (position_id) REFERENCES positions(position_id),

    CONSTRAINT fk_questions_creator
        FOREIGN KEY (created_by) REFERENCES users(user_id)
        ON DELETE SET NULL,

    CONSTRAINT fk_questions_approver
        FOREIGN KEY (approved_by) REFERENCES users(user_id)
        ON DELETE SET NULL,

    INDEX idx_questions_filter (position_id, topic_id, difficulty, status),
    INDEX idx_questions_type (question_type)
) ENGINE=InnoDB;

-- =====================================================
-- 10. INTERVIEW_SESSIONS
-- =====================================================
CREATE TABLE interview_sessions (
    session_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    user_id BIGINT UNSIGNED NOT NULL,
    cv_id BIGINT UNSIGNED,
    config_id BIGINT UNSIGNED NOT NULL,
    started_at DATETIME,
    ended_at DATETIME,
    status VARCHAR(30) DEFAULT 'PENDING',
    total_score DECIMAL(5,2),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_sessions_user
        FOREIGN KEY (user_id) REFERENCES users(user_id),

    CONSTRAINT fk_sessions_cv
        FOREIGN KEY (cv_id) REFERENCES cvs(cv_id)
        ON DELETE SET NULL,

    CONSTRAINT fk_sessions_config
        FOREIGN KEY (config_id) REFERENCES interview_configs(config_id),

    INDEX idx_sessions_user (user_id),
    INDEX idx_sessions_status (status)
) ENGINE=InnoDB;

-- =====================================================
-- 11. SESSION_TOPIC_DISTRIBUTIONS
-- =====================================================
CREATE TABLE session_topic_distributions (
    distribution_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    session_id BIGINT UNSIGNED NOT NULL,
    topic_id BIGINT UNSIGNED NOT NULL,
    requested_questions INT NOT NULL,
    final_questions INT NOT NULL,
    llm_reason TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_distribution_session
        FOREIGN KEY (session_id) REFERENCES interview_sessions(session_id)
        ON DELETE CASCADE,

    CONSTRAINT fk_distribution_topic
        FOREIGN KEY (topic_id) REFERENCES topics(topic_id),

    UNIQUE KEY uk_session_distribution (session_id, topic_id)
) ENGINE=InnoDB;

-- =====================================================
-- 12. SESSION_QUESTIONS
-- =====================================================
CREATE TABLE session_questions (
    session_question_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    session_id BIGINT UNSIGNED NOT NULL,
    question_id BIGINT UNSIGNED,
    question_text TEXT NOT NULL,
    sequence_number INT NOT NULL,
    source_type VARCHAR(50) NOT NULL,
    relevance_score DECIMAL(5,2),
    difficulty_score DECIMAL(5,2),
    novelty_score DECIMAL(5,2),
    diversity_score DECIMAL(5,2),
    selection_score DECIMAL(5,2),
    selection_reason TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_session_questions_session
        FOREIGN KEY (session_id) REFERENCES interview_sessions(session_id)
        ON DELETE CASCADE,

    CONSTRAINT fk_session_questions_question
        FOREIGN KEY (question_id) REFERENCES questions(question_id)
        ON DELETE SET NULL,

    UNIQUE KEY uk_session_sequence (session_id, sequence_number),
    INDEX idx_session_questions_question (question_id)
) ENGINE=InnoDB;

-- =====================================================
-- 13. ANSWERS
-- =====================================================
CREATE TABLE answers (
    answer_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    session_question_id BIGINT UNSIGNED NOT NULL,
    audio_path VARCHAR(500),
    duration INT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_answers_session_question
        FOREIGN KEY (session_question_id)
        REFERENCES session_questions(session_question_id)
        ON DELETE CASCADE,

    UNIQUE KEY uk_answer_session_question (session_question_id)
) ENGINE=InnoDB;

-- =====================================================
-- 14. TRANSCRIPTS
-- =====================================================
CREATE TABLE transcripts (
    transcript_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    answer_id BIGINT UNSIGNED NOT NULL,
    text LONGTEXT,
    confidence DECIMAL(5,4),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_transcripts_answer
        FOREIGN KEY (answer_id) REFERENCES answers(answer_id)
        ON DELETE CASCADE,

    UNIQUE KEY uk_transcript_answer (answer_id)
) ENGINE=InnoDB;

-- =====================================================
-- 15. AUDIO_ANALYSIS
-- =====================================================
CREATE TABLE audio_analysis (
    audio_analysis_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    answer_id BIGINT UNSIGNED NOT NULL,
    duration DECIMAL(10,2),
    bpm DECIMAL(8,2),
    pause_count INT DEFAULT 0,
    pause_duration DECIMAL(10,2),
    pitch DECIMAL(10,2),
    energy DECIMAL(10,2),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_audio_analysis_answer
        FOREIGN KEY (answer_id) REFERENCES answers(answer_id)
        ON DELETE CASCADE,

    UNIQUE KEY uk_audio_analysis_answer (answer_id)
) ENGINE=InnoDB;

-- =====================================================
-- 16. EVALUATIONS
-- =====================================================
CREATE TABLE evaluations (
    evaluation_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    answer_id BIGINT UNSIGNED NOT NULL,
    content_score DECIMAL(5,2),
    semantic_score DECIMAL(5,2),
    keyword_score DECIMAL(5,2),
    audio_score DECIMAL(5,2),
    final_score DECIMAL(5,2),
    feedback TEXT,
    evaluated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    politeness_score DECIMAL(5,2),
    positivity_score DECIMAL(5,2),
    coherence_score DECIMAL(5,2),
    personality_label VARCHAR(100),

    CONSTRAINT fk_evaluations_answer
        FOREIGN KEY (answer_id) REFERENCES answers(answer_id)
        ON DELETE CASCADE,

    UNIQUE KEY uk_evaluation_answer (answer_id)
) ENGINE=InnoDB;

-- =====================================================
-- 17. SESSION_REPORTS
-- =====================================================
CREATE TABLE session_reports (
    report_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    session_id BIGINT UNSIGNED NOT NULL,
    overall_feedback TEXT,
    strengths TEXT,
    weaknesses TEXT,
    recommendations TEXT,
    generated_at DATETIME DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_reports_session
        FOREIGN KEY (session_id) REFERENCES interview_sessions(session_id)
        ON DELETE CASCADE,

    UNIQUE KEY uk_report_session (session_id)
) ENGINE=InnoDB;
