export interface ApiResponse<T> {
  success: boolean;
  data: T;
  message: string;
  errorCode?: string | null;
  correlationId?: string | null;
  timestamp: string;
}

export interface PageResponse<T> {
  items: T[];
  page: number;
  size: number;
  totalElements: number;
  totalPages: number;
}

export type UserRole = 'USER' | 'ADMIN';
export type UserStatus = 'ACTIVE' | 'INACTIVE' | 'LOCKED';
export type SessionMode = 'STANDARD' | 'CUSTOM';
export type SessionStatus = 'PENDING' | 'IN_PROGRESS' | 'PROCESSING' | 'COMPLETED' | 'FAILED' | 'ABANDONED';
export type ReviewStatus = 'DRAFT' | 'PENDING_REVIEW' | 'APPROVED' | 'REJECTED';
export type Difficulty = 'EASY' | 'MEDIUM' | 'HARD';
export type ExperienceLevel = 'INTERN' | 'FRESHER' | 'JUNIOR' | 'MIDDLE' | 'SENIOR';
export type QuestionType =
  | 'TECHNICAL'
  | 'BEHAVIORAL'
  | 'EXPERIENCE'
  | 'SCENARIO'
  | 'PROBLEM_SOLVING'
  | 'SYSTEM_DESIGN'
  | 'DEEP_DIVE';

export interface UserProfile {
  id: number;
  fullName: string;
  email: string;
  role: UserRole;
  status: UserStatus;
  targetLevel?: ExperienceLevel | null;
  createdAt: string;
}

export interface AuthResponse {
  accessToken: string;
  refreshToken: string;
  user: UserProfile;
}

export interface FieldItem {
  id: number;
  fieldCode: string;
  fieldName: string;
  description?: string | null;
  isActive: boolean;
}

export interface PositionItem {
  id: number;
  fieldId: number;
  fieldName?: string;
  positionCode: string;
  positionName: string;
  description?: string | null;
  isActive: boolean;
}

export interface TopicItem {
  id: number;
  topicCode: string;
  topicName: string;
  category?: string | null;
  description?: string | null;
  isActive: boolean;
}

export interface InterviewTypeItem {
  id: number;
  typeCode: string;
  typeName: string;
  description?: string | null;
  isActive: boolean;
}

export interface CvItem {
  id: number;
  fileName: string;
  fileSize: number;
  mimeType?: string | null;
  parseStatus: 'PENDING' | 'PARSED' | 'FAILED';
  parsedProfile?: Record<string, unknown> | null;
  createdAt: string;
  updatedAt?: string;
}

export interface QuestionItem {
  id: number;
  questionCode: string;
  questionText: string;
  questionType: QuestionType;
  difficulty: Difficulty;
  applicableLevels: ExperienceLevel[];
  cognitiveLevel?: string | null;
  intent?: string | null;
  coreConcepts: string[];
  expectedKeywords: string[];
  rubricCriteria: string[];
  answerOutline?: string | null;
  followUpQuestions: string[];
  positionIds: number[];
  positionNames?: string[];
  topicIds: number[];
  topicNames?: string[];
  sourceType: string;
  status: ReviewStatus;
  suggestedMetadata?: Record<string, unknown> | null;
  confirmedMetadata?: Record<string, unknown> | null;
  contributorId?: number | null;
  contributorName?: string | null;
  reviewNotes?: string | null;
  reviewedAt?: string | null;
  createdAt: string;
}

export interface SessionQuestionItem {
  sessionQuestionId: number;
  questionId?: number | null;
  parentSessionQuestionId?: number | null;
  isFollowUp: boolean;
  includeInMainAverage: boolean;
  questionText: string;
  sequenceNumber: number;
  sourceType: string;
  topicName?: string | null;
  difficulty?: string | null;
  questionType?: string | null;
  hasFollowUpAvailable?: boolean;
  answered?: boolean;
  transcriptText?: string | null;
}

export interface InterviewSessionDetail {
  sessionId: number;
  sessionMode: SessionMode;
  title?: string | null;
  positionName?: string | null;
  interviewTypeName?: string | null;
  level: string;
  difficulty: string;
  status: SessionStatus;
  totalQuestions: number;
  totalScore?: number | null;
  startedAt?: string | null;
  endedAt?: string | null;
  createdAt: string;
  questions: SessionQuestionItem[];
}

export interface SessionStatusResponse {
  sessionId: number;
  status: SessionStatus;
  evaluatedCount: number;
  totalAnswered: number;
  reportReady: boolean;
}

export interface CriterionScore {
  criterionKey: string;
  criterionName: string;
  score0To4: number;
  score0To100: number;
  weight: number;
  justification: string;
}

export interface ConceptCheck {
  concept: string;
  status: 'COVERED' | 'PARTIAL' | 'MISSING';
  evidence: string;
}

export interface ContentEvaluation {
  contentScore: number;
  relevanceScore: number;
  keywordScore: number;
  completenessScore: number;
  finalScore: number;
  criteriaScores: CriterionScore[];
  conceptChecks: ConceptCheck[];
  evidence: string[];
  strengths: string[];
  improvements: string[];
  semanticRelevanceScore?: number | null;
  semanticRelevanceSignal?: string | null;
  isFollowUp: boolean;
  includeInMainAverage: boolean;
}

export interface DeliveryMetrics {
  available: boolean;
  wpm?: number | null;
  audioDurationSec?: number | null;
  speechDurationSec?: number | null;
  silenceRatio?: number | null;
  longPauseCount?: number | null;
  longPauseDurationSec?: number | null;
  fillerWordCount?: number | null;
  fillerWordRatio?: number | null;
  pitchMeanHz?: number | null;
  pitchStdHz?: number | null;
  rmsMean?: number | null;
  rmsStd?: number | null;
  observations: string[];
}

export interface CommunicationFeedback {
  structureFeedback: string;
  coherenceFeedback: string;
  professionalToneFeedback: string;
  evidence: string[];
}

export interface ReportQuestionItem {
  sessionQuestionId: number;
  questionId?: number | null;
  sequenceNumber: number;
  questionText: string;
  topicName?: string | null;
  difficulty?: string | null;
  isFollowUp: boolean;
  includeInMainAverage: boolean;
  transcript?: string | null;
  audioUrl?: string | null;
  gateDecision?: string | null;
  gateReason?: string | null;
  contentEvaluation?: ContentEvaluation | null;
  deliveryMetrics?: DeliveryMetrics | null;
  communicationFeedback?: CommunicationFeedback | null;
}

export interface TopicBreakdownItem {
  topicName: string;
  averageScore: number;
  questionCount: number;
}

export interface SessionReportResponse {
  sessionId: number;
  sessionMode: SessionMode;
  title?: string | null;
  positionName?: string | null;
  level: string;
  interviewTypeName?: string | null;
  mainQuestionAverageScore: number;
  totalQuestionsAnswered: number;
  totalQuestions: number;
  durationSeconds?: number | null;
  overallFeedback: string;
  strengths: string[];
  weaknesses: string[];
  recommendations: string[];
  topicBreakdown: TopicBreakdownItem[];
  deliverySummary?: Record<string, unknown> | null;
  communicationSummary?: string | null;
  generatedAt: string;
  items: ReportQuestionItem[];
}

export interface QuestionBrowseItem {
  id: number;
  questionCode: string;
  questionText: string;
  questionType: QuestionType;
  difficulty: Difficulty;
  applicableLevels: ExperienceLevel[];
  cognitiveLevel?: string | null;
  intent?: string | null;
  coreConcepts: string[];
  expectedKeywords: string[];
  answerOutline?: string | null;
  positionIds: number[];
  positionNames: string[];
  topicIds: number[];
  topicNames: string[];
  usageCount: number;
  starCount: number;
  starredByMe: boolean;
  commentCount: number;
  createdAt: string;
}

export interface QuestionStarResponse {
  questionId: number;
  starred: boolean;
  starCount: number;
}

export interface QuestionCommentItem {
  id: number;
  questionId: number;
  userId: number;
  authorName: string;
  content: string;
  canDelete: boolean;
  createdAt: string;
}
