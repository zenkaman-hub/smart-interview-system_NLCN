# BACKEND API CONTRACTS — Frontend (Next.js) ↔ Core Backend (Spring Boot)

> **Status:** `LOCKED` (Wave 0 Foundation). All Wave 1–3 Backend & Frontend agents MUST adhere strictly to this contract.
> **Base URL (dev):** `http://localhost:8080/api/v1`
> **Auth Header:** `Authorization: Bearer <accessToken>` (except `/auth/register`, `/auth/login`, `/auth/refresh`, `/health`).

---

## 1. Standard Envelopes

### `ApiResponse<T>`
```json
{
  "success": true,
  "data": {},
  "message": "OK",
  "errorCode": null,
  "correlationId": "uuid-v4",
  "timestamp": "2026-12-06T15:30:00Z"
}
```

### `PageResponse<T>`
```json
{
  "items": [],
  "page": 0,
  "size": 20,
  "totalElements": 100,
  "totalPages": 5
}
```

### Standard `ErrorCode` Enum
`VALIDATION_ERROR (400)`, `BAD_REQUEST (400)`, `UNAUTHORIZED (401)`, `TOKEN_EXPIRED (401)`, `FORBIDDEN (403)`, `RESOURCE_NOT_FOUND (404)`, `DUPLICATE_RESOURCE (409)`, `BUSINESS_RULE_VIOLATION (422)`, `SELF_APPROVAL_NOT_ALLOWED (422)`, `FILE_TOO_LARGE (413)`, `UNSUPPORTED_FILE_TYPE (415)`, `AI_SERVICE_ERROR (502)`, `AI_SERVICE_TIMEOUT (504)`, `INTERNAL_ERROR (500)`.

---

## 2. Wave 1 Endpoints

### 2.1. Auth & User (`Agent B1`)
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `POST` | `/auth/register` | Public | `{ fullName, email, password, targetLevel? }` → `AuthResponse { accessToken, refreshToken, user }` |
| `POST` | `/auth/login` | Public | `{ email, password }` → `AuthResponse` |
| `POST` | `/auth/refresh` | Public | `{ refreshToken }` → `AuthResponse` |
| `GET` | `/users/me` | USER | Current user profile `UserResponse { id, fullName, email, role, status, targetLevel, createdAt }` |
| `PUT` | `/users/me` | USER | `{ fullName, targetLevel? }` → `UserResponse` |
| `PUT` | `/users/me/password` | USER | `{ currentPassword, newPassword }` → `Void` |

### 2.2. CV Management (`Agent B1`)
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `POST` | `/cvs/upload` | USER | `multipart/form-data` (`file`: `.pdf`/`.docx` ≤ 5MB) → saves file, calls FastAPI `/api/v1/cv/parse` → `CvResponse` |
| `GET` | `/cvs` | USER | List current user's CVs → `CvResponse[]` |
| `GET` | `/cvs/{cvId}` | USER (owner) | Get CV detail with `parsedProfile` → `CvResponse` |
| `DELETE` | `/cvs/{cvId}` | USER (owner) | Delete CV + file |

### 2.3. Catalog (`Agent B2`)
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/catalog/fields` | USER | List active IT fields |
| `GET` | `/catalog/positions?fieldId=` | USER | List active positions (includes `positionCode`, `fieldId`, `fieldName`) |
| `GET` | `/catalog/topics?positionId=` | USER | List active topics (filtered by `interview_topics` if `positionId` provided) |
| `GET` | `/catalog/interview-types` | USER | List active interview types (`TECHNICAL`, `BEHAVIORAL`, `EXPERIENCE`, `MIXED`) |
| `POST/PUT/DELETE` | `/admin/catalog/{fields\|positions\|topics\|interview-types\|interview-topics}` | ADMIN | Full CRUD for catalog entities |

### 2.4. Question Bank & Community Contribution (`Agent B2` — `DEC-002`, `DEC-005`)
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `POST` | `/questions/suggest-metadata` | USER | `{ questionText, positionCode?, topicCode? }` → proxies FastAPI `/api/v1/questions/suggest-metadata` |
| `POST` | `/questions/check-duplicates` | USER | `{ questionText, topK? }` → proxies FastAPI `/api/v1/questions/duplicates` |
| `POST` | `/questions/contribute` | USER | `{ questionText, positionIds, topicIds, questionType, difficulty, applicableLevels, cognitiveLevel, intent, coreConcepts, expectedKeywords, rubricCriteria, answerOutline, followUpQuestions, suggestedMetadata, confirmedMetadata }` → creates `PENDING_REVIEW` question |
| `GET` | `/questions/my-contributions` | USER | List questions contributed by current user + review status/notes |
| `GET` | `/admin/questions` | ADMIN | Paginated filterable question list (`status`, `positionId`, `topicId`, `difficulty`, `q`, `page`, `size`) |
| `POST/PUT/DELETE` | `/admin/questions` | ADMIN | Admin create/update/delete question (triggers FastAPI `/api/v1/embeddings/index/sync` when `APPROVED`) |
| `GET` | `/admin/review/queue` | ADMIN | Paginated `PENDING_REVIEW` queue with `suggestedMetadata`, `confirmedMetadata`, and duplicate check summary |
| `POST` | `/admin/review/{questionId}/decision` | ADMIN | `{ decision: "APPROVED" \| "REJECTED" \| "CHANGES_REQUESTED", notes }` — blocks self-approval (`contributorId != adminId`); logs `question_moderation_logs`; on `APPROVED`, syncs vector index |
| `GET/PATCH` | `/admin/users` | ADMIN | List users, update `status` (`ACTIVE`/`LOCKED`) or `role` |

---

## 3. Wave 2 Endpoints

### 3.1. Interview Sessions & Selector (`Agent B3` — `DEC-008`)
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `POST` | `/sessions` | USER | Create `STANDARD` or `CUSTOM` session:<br/>- `STANDARD`: `{ sessionMode: "STANDARD", positionId, interviewTypeId, level, difficulty, totalQuestions, cvId?, topicIds?, autoTopicDistribution, jdText? }` → calls FastAPI `/api/v1/cv/personalization` (if CV) + `/api/v1/questions/score-candidates` → saves `session_questions`.<br/>- `CUSTOM`: `{ sessionMode: "CUSTOM", title?, level, difficulty, customQuestions: [{ questionText, questionType, difficulty, topicName?, coreConcepts, expectedKeywords, rubricCriteria, answerOutline }] }` → saves snapshots with `questionId = null`. |
| `GET` | `/sessions/{sessionId}` | USER (owner) | Session detail + ordered `session_questions` (without exposing answers/scores while `IN_PROGRESS`) |
| `POST` | `/sessions/{sessionId}/start` | USER (owner) | Mark `IN_PROGRESS`, set `startedAt` |
| `POST` | `/sessions/{sessionId}/questions/{sessionQuestionId}/follow-up` | USER (owner) | Generate/unlock next follow-up question (`isFollowUp=true, includeInMainAverage=false`) from `follow_up_questions` snapshot |
| `POST` | `/sessions/{sessionId}/complete` | USER (owner) | Set status `PROCESSING`, trigger async evaluation & report synthesis, return `{ sessionId, status: "PROCESSING" }` |
| `GET` | `/sessions/{sessionId}/status` | USER (owner) | Polling endpoint for `/report/processing`: `{ sessionId, status, evaluatedCount, totalAnswered, reportReady }` |

### 3.2. Answers, Audio Processing & Evaluation (`Agent B4` — `DEC-007`)
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `POST` | `/sessions/{sessionId}/questions/{sessionQuestionId}/audio` | USER (owner) | `multipart/form-data` (`file`: audio blob) → saves to `storage/audios`, calls FastAPI `/api/v1/audio/process` → stores `answers`, `transcripts`, `audio_analysis` → returns `{ answerId, transcript, deliveryMetrics }` |
| `PUT` | `/sessions/{sessionId}/questions/{sessionQuestionId}/answer` | USER (owner) | `{ transcriptText, durationSec? }` → save/update text answer or user-edited transcript before moving to next question |
| `GET` | `/answers/{answerId}/audio` | USER (owner) | Stream saved audio file for playback in Report page |

---

## 4. Wave 3 Endpoints

### 4.1. Reports, History, Progress & Dashboard (`Agent B5`)
| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/reports/{sessionId}` | USER (owner) | Full `SessionReportResponse`: overall score (`mainQuestionAverageScore`), summary, strengths, weaknesses, recommendations, `topicBreakdown[]`, `deliverySummary`, `communicationSummary`, and per-question `items[]` with 3-block `DEC-007` evaluation (`contentEvaluation`, `deliveryMetrics`, `communicationFeedback`, `isFollowUp`, `includeInMainAverage`, `transcript`, `audioUrl`) |
| `GET` | `/history?page=&size=&positionId=&sessionMode=` | USER | Paginated past sessions of current user |
| `GET` | `/progress?days=30` | USER | Score trend over time, topic mastery breakdown, practice streak, weakest topics |
| `GET` | `/dashboard/summary` | USER | Aggregated stats for Dashboard (`totalSessions`, `averageScore`, `totalQuestionsAnswered`, `recentSessions`, `skillBars`, `recommendedTopics`) |
