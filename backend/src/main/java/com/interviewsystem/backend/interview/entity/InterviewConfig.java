package com.interviewsystem.backend.interview.entity;

import com.interviewsystem.backend.common.entity.BaseEntity;
import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

@Getter
@Setter
@NoArgsConstructor
@Entity
@Table(name = "interview_configs")
public class InterviewConfig extends BaseEntity {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Column(name = "config_id")
    private Long id;

    @Column(name = "position_id")
    private Long positionId;

    @Column(name = "interview_type_id")
    private Long interviewTypeId;

    @Column(name = "level", nullable = false, length = 50)
    private String level = "JUNIOR";

    @Column(name = "difficulty", nullable = false, length = 50)
    private String difficulty = "MEDIUM";

    @Column(name = "total_questions", nullable = false)
    private Integer totalQuestions = 5;

    @Column(name = "duration_minutes", nullable = false)
    private Integer durationMinutes = 15;
}
