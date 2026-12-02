"""Quản lý lưu trữ, cache và đồng bộ chỉ mục vector embedding cục bộ cho Question Bank (T3.6).

Chức năng chính:
- Lưu và tải lại chỉ mục vector gọn nhẹ trên đĩa (`vectors.npy` + `metadata.json`) với cơ chế ghi nguyên tử.
- Ánh xạ `question_id` <-> vector để tra cứu O(1), lưu kèm thông tin tối thiểu phục vụ hiển thị kết quả AI.
- Cache embedding theo mã băm `text_hash` (SHA-256) nhằm không phải tạo lại vector cho câu hỏi không đổi.
- Hỗ trợ cập nhật vector khi câu hỏi đổi nội dung, xóa vector khi câu hỏi không còn hợp lệ/bị từ chối,
  kiểm tra tính nhất quán ID-vector và đồng bộ từ Spring Boot hoặc tệp JSONL xuất từ MySQL (`DEC-001`, `DEC-005`).
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import threading
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

from app.core.exceptions import AppException
from app.pipelines.question_bank.embedding import PIPELINE_VERSION, InputType, normalize_text
from app.services.embedding_service import EmbeddingService

logger = logging.getLogger("app.pipelines.question_bank.index_store")

INDEX_FORMAT_VERSION = "1.0.0"
VECTORS_FILENAME = "vectors.npy"
METADATA_FILENAME = "metadata.json"


def _utc_now_iso() -> str:
    """Trả về chuỗi mốc thời gian hiện tại theo chuẩn ISO-8601 UTC."""
    return datetime.now(timezone.utc).isoformat()


def compute_text_hash(text: str) -> str:
    """Tính mã băm SHA-256 của văn bản sau khi chuẩn hóa để kiểm tra cache embedding."""
    normalized = normalize_text(text)
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class IndexedQuestionMeta:
    """Thông tin tối thiểu gắn với mỗi vector trong chỉ mục (chỉ phục vụ hiển thị/lọc AI)."""

    question_id: str
    question_text: str
    text_hash: str
    topic_ids: list[str] = field(default_factory=list)
    position_ids: list[str] = field(default_factory=list)
    review_status: str = "APPROVED"
    updated_at: str = field(default_factory=_utc_now_iso)

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> IndexedQuestionMeta:
        """Khởi tạo đối tượng `IndexedQuestionMeta` từ dictionary đã nạp từ JSON."""
        return cls(
            question_id=str(data["question_id"]),
            question_text=str(data["question_text"]),
            text_hash=str(data["text_hash"]),
            topic_ids=[str(x) for x in data.get("topic_ids", [])],
            position_ids=[str(x) for x in data.get("position_ids", [])],
            review_status=str(data.get("review_status", "APPROVED")),
            updated_at=str(data.get("updated_at", _utc_now_iso())),
        )


@dataclass(frozen=True)
class SyncSummary:
    """Thống kê kết quả sau mỗi lần đồng bộ hoặc cập nhật chỉ mục vector."""

    total_in_index: int
    dimension: int
    encoded_count: int
    reused_count: int
    updated_count: int
    removed_count: int
    skipped_unapproved_count: int
    saved_to_disk: bool


class LocalEmbeddingIndex:
    """Quản lý chỉ mục vector cục bộ trên RAM + đĩa, tách biệt khỏi nguồn dữ liệu chính MySQL."""

    def __init__(
        self,
        storage_dir: str | Path,
        *,
        model_name: str = "intfloat/multilingual-e5-base",
        pipeline_version: str = PIPELINE_VERSION,
        input_type: InputType = "passage",
        normalized: bool = True,
    ) -> None:
        """Khởi tạo đối tượng quản lý chỉ mục vector tại thư mục lưu trữ chỉ định."""
        self.storage_dir = Path(storage_dir)
        self.vectors_path = self.storage_dir / VECTORS_FILENAME
        self.metadata_path = self.storage_dir / METADATA_FILENAME

        self.model_name = model_name
        self.pipeline_version = pipeline_version
        self.input_type: InputType = input_type
        self.normalized = normalized
        self.updated_at: str = _utc_now_iso()

        self._lock = threading.RLock()
        self._items: list[IndexedQuestionMeta] = []
        self._id_to_pos: dict[str, int] = {}
        self._vectors: np.ndarray = np.empty((0, 0), dtype=np.float32)

    @property
    def count(self) -> int:
        """Trả về tổng số câu hỏi hiện đang có vector trong chỉ mục."""
        with self._lock:
            return len(self._items)

    @property
    def dimension(self) -> int:
        """Trả về số chiều vector của chỉ mục (0 nếu chỉ mục đang rỗng)."""
        with self._lock:
            if self._vectors.ndim == 2 and self._vectors.shape[0] > 0:
                return int(self._vectors.shape[1])
            return 0

    def has_question(self, question_id: str) -> bool:
        """Kiểm tra `question_id` đã tồn tại trong chỉ mục hay chưa."""
        with self._lock:
            return question_id in self._id_to_pos

    def list_question_ids(self) -> list[str]:
        """Trả về danh sách toàn bộ `question_id` đang có trong chỉ mục theo đúng thứ tự hàng."""
        with self._lock:
            return [item.question_id for item in self._items]

    def get_entry(self, question_id: str) -> IndexedQuestionMeta | None:
        """Lấy metadata hiển thị của câu hỏi theo `question_id` (hoặc None nếu không tồn tại)."""
        with self._lock:
            pos = self._id_to_pos.get(question_id)
            if pos is None:
                return None
            return self._items[pos]

    def get_vector(self, question_id: str) -> list[float] | None:
        """Truy xuất vector embedding (dạng list[float]) theo `question_id` với độ phức tạp O(1)."""
        with self._lock:
            pos = self._id_to_pos.get(question_id)
            if pos is None:
                return None
            return [float(x) for x in self._vectors[pos].tolist()]

    def get_matrix_snapshot(self) -> tuple[list[IndexedQuestionMeta], np.ndarray]:
        """Trả về bản sao an toàn của danh sách metadata và ma trận vector để tìm kiếm similarity."""
        with self._lock:
            return list(self._items), self._vectors.copy()

    def _rebuild_id_map(self) -> None:
        """Xây dựng lại bảng ánh xạ `question_id -> chỉ số hàng` từ danh sách `_items`."""
        self._id_to_pos = {item.question_id: idx for idx, item in enumerate(self._items)}

    def validate_consistency(self) -> None:
        """Kiểm tra chặt chẽ tính nhất quán giữa danh sách ID, bảng ánh xạ và ma trận vector."""
        with self._lock:
            n_items = len(self._items)
            if len(self._id_to_pos) != n_items:
                raise AppException(
                    error_code="EMBEDDING_INDEX_CORRUPTED",
                    message=(
                        f"Chỉ mục không nhất quán: {n_items} bản ghi nhưng chỉ có "
                        f"{len(self._id_to_pos)} mã ID duy nhất."
                    ),
                    status_code=500,
                )

            if n_items == 0:
                if self._vectors.size != 0:
                    raise AppException(
                        error_code="EMBEDDING_INDEX_CORRUPTED",
                        message="Chỉ mục rỗng nhưng ma trận vector vẫn còn dữ liệu.",
                        status_code=500,
                    )
                return

            if self._vectors.ndim != 2 or self._vectors.shape[0] != n_items:
                raise AppException(
                    error_code="EMBEDDING_INDEX_CORRUPTED",
                    message=(
                        f"Số hàng ma trận vector ({self._vectors.shape}) không khớp "
                        f"số bản ghi metadata ({n_items})."
                    ),
                    status_code=500,
                )

            if self._vectors.shape[1] <= 0:
                raise AppException(
                    error_code="EMBEDDING_INDEX_CORRUPTED",
                    message="Số chiều vector trong chỉ mục không hợp lệ (<= 0).",
                    status_code=500,
                )

            if not np.isfinite(self._vectors).all():
                raise AppException(
                    error_code="EMBEDDING_INDEX_CORRUPTED",
                    message="Ma trận vector trong chỉ mục chứa giá trị NaN hoặc Inf.",
                    status_code=500,
                )

            for idx, item in enumerate(self._items):
                if self._id_to_pos.get(item.question_id) != idx:
                    raise AppException(
                        error_code="EMBEDDING_INDEX_CORRUPTED",
                        message=f"Ánh xạ vị trí của question_id='{item.question_id}' bị lệch.",
                        status_code=500,
                    )

    def save(self) -> None:
        """Lưu toàn bộ ma trận vector và metadata xuống đĩa bằng cơ chế ghi nguyên tử."""
        with self._lock:
            self.validate_consistency()
            self.storage_dir.mkdir(parents=True, exist_ok=True)
            self.updated_at = _utc_now_iso()

            metadata_payload = {
                "index_format_version": INDEX_FORMAT_VERSION,
                "model_name": self.model_name,
                "pipeline_version": self.pipeline_version,
                "input_type": self.input_type,
                "normalized": self.normalized,
                "dimension": self.dimension,
                "count": len(self._items),
                "updated_at": self.updated_at,
                "items": [asdict(item) for item in self._items],
            }

            tmp_vectors = self.storage_dir / f"{VECTORS_FILENAME}.tmp"
            tmp_metadata = self.storage_dir / f"{METADATA_FILENAME}.tmp"

            with open(tmp_vectors, "wb") as f_vec:
                np.save(f_vec, self._vectors.astype(np.float32, copy=False))
            tmp_metadata.write_text(
                json.dumps(metadata_payload, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )

            os.replace(tmp_vectors, self.vectors_path)
            os.replace(tmp_metadata, self.metadata_path)
            logger.info(
                "Đã lưu chỉ mục vector tại '%s' (count=%d, dim=%d).",
                self.storage_dir,
                len(self._items),
                self.dimension,
            )

    def load(self) -> bool:
        """Tải lại chỉ mục vector từ đĩa khi khởi động; trả về False nếu chưa có tệp lưu."""
        with self._lock:
            if not self.metadata_path.exists() and not self.vectors_path.exists():
                self._items = []
                self._id_to_pos = {}
                self._vectors = np.empty((0, 0), dtype=np.float32)
                return False

            if not self.metadata_path.exists() or not self.vectors_path.exists():
                raise AppException(
                    error_code="EMBEDDING_INDEX_INCOMPLETE",
                    message=(
                        "Thiếu tệp chỉ mục vector trên đĩa (cần đủ cả `vectors.npy` và `metadata.json`)."
                    ),
                    status_code=500,
                )

            try:
                raw_meta = json.loads(self.metadata_path.read_text(encoding="utf-8"))
                loaded_vectors = np.load(self.vectors_path, allow_pickle=False)
            except Exception as exc:
                logger.exception("Lỗi đọc tệp chỉ mục vector tại '%s'", self.storage_dir)
                raise AppException(
                    error_code="EMBEDDING_INDEX_LOAD_FAILED",
                    message="Không thể đọc tệp chỉ mục vector cục bộ.",
                    status_code=500,
                ) from exc

            loaded_items = [IndexedQuestionMeta.from_dict(item) for item in raw_meta.get("items", [])]
            expected_dim = int(raw_meta.get("dimension", 0))

            self.model_name = str(raw_meta.get("model_name", self.model_name))
            self.pipeline_version = str(raw_meta.get("pipeline_version", self.pipeline_version))
            self.input_type = raw_meta.get("input_type", self.input_type)
            self.normalized = bool(raw_meta.get("normalized", self.normalized))
            self.updated_at = str(raw_meta.get("updated_at", _utc_now_iso()))

            self._items = loaded_items
            self._rebuild_id_map()
            self._vectors = np.asarray(loaded_vectors, dtype=np.float32)

            self.validate_consistency()
            if self.count > 0 and expected_dim > 0 and self.dimension != expected_dim:
                raise AppException(
                    error_code="EMBEDDING_INDEX_CORRUPTED",
                    message=(
                        f"Số chiều trong metadata ({expected_dim}) không khớp ma trận ({self.dimension})."
                    ),
                    status_code=500,
                )

            logger.info(
                "Đã tải lại chỉ mục vector từ '%s' (count=%d, dim=%d, model=%s).",
                self.storage_dir,
                self.count,
                self.dimension,
                self.model_name,
            )
            return True

    def upsert_with_vectors(
        self,
        entries: Sequence[IndexedQuestionMeta],
        vectors: Sequence[Sequence[float]],
    ) -> tuple[int, int]:
        """Thêm mới hoặc ghi đè vector theo `question_id`; trả về `(added_count, updated_count)`."""
        if len(entries) != len(vectors):
            raise AppException(
                error_code="EMBEDDING_INDEX_INPUT_MISMATCH",
                message="Số lượng bản ghi metadata và số lượng vector không khớp.",
                status_code=400,
            )
        if not entries:
            return 0, 0

        new_matrix = np.asarray(vectors, dtype=np.float32)
        if new_matrix.ndim != 2 or new_matrix.shape[1] <= 0 or not np.isfinite(new_matrix).all():
            raise AppException(
                error_code="EMBEDDING_OUTPUT_INVALID",
                message="Ma trận vector đưa vào chỉ mục không hợp lệ.",
                status_code=400,
            )

        with self._lock:
            if self.count > 0 and self.dimension != new_matrix.shape[1]:
                raise AppException(
                    error_code="EMBEDDING_DIMENSION_MISMATCH",
                    message=(
                        f"Chiều vector mới ({new_matrix.shape[1]}) không khớp "
                        f"chỉ mục hiện có ({self.dimension})."
                    ),
                    status_code=400,
                )

            added_count = 0
            updated_count = 0
            to_append_items: list[IndexedQuestionMeta] = []
            to_append_vecs: list[np.ndarray] = []

            for entry, vec_row in zip(entries, new_matrix):
                existing_pos = self._id_to_pos.get(entry.question_id)
                if existing_pos is not None:
                    self._items[existing_pos] = entry
                    self._vectors[existing_pos] = vec_row
                    updated_count += 1
                else:
                    to_append_items.append(entry)
                    to_append_vecs.append(vec_row)
                    added_count += 1

            if to_append_items:
                append_block = np.vstack(to_append_vecs).astype(np.float32, copy=False)
                if self.count == 0:
                    self._vectors = append_block
                else:
                    self._vectors = np.vstack([self._vectors, append_block])
                self._items.extend(to_append_items)
                self._rebuild_id_map()

            self.validate_consistency()
            return added_count, updated_count

    def remove_questions(self, question_ids: Sequence[str]) -> int:
        """Xóa các vector thuộc danh sách `question_id` không còn hợp lệ khỏi chỉ mục."""
        target_ids = {str(qid) for qid in question_ids if str(qid).strip()}
        if not target_ids:
            return 0

        with self._lock:
            if self.count == 0:
                return 0

            keep_indices: list[int] = []
            kept_items: list[IndexedQuestionMeta] = []
            removed_count = 0

            for idx, item in enumerate(self._items):
                if item.question_id in target_ids:
                    removed_count += 1
                else:
                    keep_indices.append(idx)
                    kept_items.append(item)

            if removed_count == 0:
                return 0

            self._items = kept_items
            if keep_indices:
                self._vectors = self._vectors[keep_indices].copy()
            else:
                self._vectors = np.empty((0, 0), dtype=np.float32)

            self._rebuild_id_map()
            self.validate_consistency()
            return removed_count

    def sync_from_records(
        self,
        records: Sequence[Mapping[str, Any]],
        embedding_service: EmbeddingService,
        *,
        approved_only: bool = False,
        prune_missing: bool = False,
        remove_ids: Sequence[str] | None = None,
        force_reencode: bool = False,
        auto_save: bool = True,
    ) -> SyncSummary:
        """Đồng bộ chỉ mục từ payload Spring Boot hoặc bản xuất MySQL/JSONL có tận dụng cache.

        Quy tắc xử lý:
        - Nếu đổi mô hình (`model_name`) hoặc `force_reencode=True`: mã hóa lại toàn bộ câu hợp lệ.
        - Nếu câu đã có trong chỉ mục với cùng `text_hash`: tái sử dụng vector đã cache (không encode lại),
          nhưng vẫn cập nhật metadata (`topic_ids`, `position_ids`, `review_status`) nếu có thay đổi.
        - Nếu `question_text` thay đổi: mã hóa lại và cập nhật vector mới.
        - Nếu `approved_only=True`: bỏ qua câu không ở trạng thái `APPROVED` và xóa khỏi chỉ mục nếu trước đó từng tồn tại.
        - Nếu `prune_missing=True`: xóa các ID cũ không còn xuất hiện trong danh sách `records`.
        """
        with self._lock:
            service_model = embedding_service.model_name
            model_changed = self.count > 0 and self.model_name != service_model
            if model_changed:
                logger.info(
                    "Phát hiện đổi mô hình embedding (%s -> %s); xây dựng lại toàn bộ chỉ mục.",
                    self.model_name,
                    service_model,
                )
                self._items = []
                self._id_to_pos = {}
                self._vectors = np.empty((0, 0), dtype=np.float32)
            self.model_name = service_model
            self.pipeline_version = embedding_service.pipeline_version

            # Khử trùng theo question_id (giữ bản ghi mới nhất nếu đầu vào lặp ID)
            dedup_records: dict[str, Mapping[str, Any]] = {}
            for rec in records:
                qid = str(rec.get("question_id", "")).strip()
                if not qid:
                    raise AppException(
                        error_code="INVALID_SYNC_RECORD",
                        message="Bản ghi đồng bộ thiếu trường bắt buộc `question_id`.",
                        status_code=422,
                    )
                dedup_records[qid] = rec

            ids_to_remove: set[str] = {str(qid) for qid in (remove_ids or []) if str(qid).strip()}
            skipped_unapproved = 0
            valid_targets: list[tuple[str, str, IndexedQuestionMeta]] = []

            for qid, rec in dedup_records.items():
                status = str(rec.get("review_status", "APPROVED")).strip().upper()
                if approved_only and status != "APPROVED":
                    skipped_unapproved += 1
                    if self.has_question(qid):
                        ids_to_remove.add(qid)
                    continue

                raw_text = str(rec.get("question_text", ""))
                cleaned_text = embedding_service.preprocess_text(
                    raw_text,
                    field_name=f"records[{qid}].question_text",
                )
                text_hash = compute_text_hash(cleaned_text)
                meta = IndexedQuestionMeta(
                    question_id=qid,
                    question_text=cleaned_text,
                    text_hash=text_hash,
                    topic_ids=[str(t) for t in rec.get("topic_ids", [])],
                    position_ids=[str(p) for p in rec.get("position_ids", [])],
                    review_status=status,
                )
                valid_targets.append((qid, cleaned_text, meta))

            if prune_missing:
                incoming_valid_ids = {qid for qid, _, _ in valid_targets}
                for existing_id in self.list_question_ids():
                    if existing_id not in incoming_valid_ids:
                        ids_to_remove.add(existing_id)

            removed_count = self.remove_questions(list(ids_to_remove))

            to_encode_metas: list[IndexedQuestionMeta] = []
            to_encode_texts: list[str] = []
            reused_count = 0
            metadata_only_updated = 0

            for qid, cleaned_text, meta in valid_targets:
                existing = self.get_entry(qid)
                if (
                    not force_reencode
                    and not model_changed
                    and existing is not None
                    and existing.text_hash == meta.text_hash
                ):
                    reused_count += 1
                    if (
                        existing.topic_ids != meta.topic_ids
                        or existing.position_ids != meta.position_ids
                        or existing.review_status != meta.review_status
                    ):
                        pos = self._id_to_pos[qid]
                        self._items[pos] = meta
                        metadata_only_updated += 1
                else:
                    to_encode_metas.append(meta)
                    to_encode_texts.append(cleaned_text)

            encoded_vectors: list[list[float]] = []
            chunk_size = max(1, embedding_service.max_texts_per_call)
            for start in range(0, len(to_encode_texts), chunk_size):
                chunk = to_encode_texts[start : start + chunk_size]
                batch_res = embedding_service.embed_texts(
                    chunk,
                    input_type=self.input_type,
                    normalize=self.normalized,
                )
                encoded_vectors.extend(batch_res.embeddings)

            _, vec_updated_count = self.upsert_with_vectors(to_encode_metas, encoded_vectors)
            total_updated = vec_updated_count + metadata_only_updated

            saved = False
            if auto_save:
                self.save()
                saved = True

            return SyncSummary(
                total_in_index=self.count,
                dimension=self.dimension,
                encoded_count=len(to_encode_metas),
                reused_count=reused_count,
                updated_count=total_updated,
                removed_count=removed_count,
                skipped_unapproved_count=skipped_unapproved,
                saved_to_disk=saved,
            )


def load_jsonl_questions(source_path: str | Path) -> list[dict[str, Any]]:
    """Đọc danh sách bản ghi câu hỏi từ một tệp `.jsonl` hoặc toàn bộ thư mục chứa `.jsonl`."""
    path = Path(source_path)
    if not path.exists():
        raise FileNotFoundError(f"Không tìm thấy đường dẫn dữ liệu câu hỏi: {path}")

    jsonl_files = sorted(path.glob("*.jsonl")) if path.is_dir() else [path]
    records: list[dict[str, Any]] = []
    for file_path in jsonl_files:
        for line_no, raw_line in enumerate(file_path.read_text(encoding="utf-8").splitlines(), start=1):
            stripped = raw_line.strip()
            if not stripped:
                continue
            try:
                records.append(json.loads(stripped))
            except json.JSONDecodeError as exc:
                raise ValueError(f"Lỗi JSON tại {file_path.name}:{line_no}: {exc}") from exc
    return records
