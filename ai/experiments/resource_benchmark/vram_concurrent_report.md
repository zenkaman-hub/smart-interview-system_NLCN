# Báo cáo đo RAM & VRAM đồng thời: `multilingual-e5-base` + `PhoWhisper-small`

- **Thời điểm đo:** 2026-12-06 09:09 UTC
- **GPU kiểm thử:** `NVIDIA GeForce RTX 2050` (`4096 MB` VRAM)
- **Mục tiêu:** Kiểm chứng độ ổn định bộ nhớ khi AI Service tải đồng thời `intfloat/multilingual-e5-base` và `vinai/PhoWhisper-small` (`fp16=True`) trên GPU 4 GB VRAM.

## 1. Bảng kết quả đo thực tế

| Cấu hình (`EMBEDDING` / `ASR`) | Trạng thái | RAM RSS sau tải 2 model (MB) | VRAM Allocated (MB) | VRAM Peak Allocated (MB) | VRAM Peak Reserved (MB) | VRAM trống còn lại (MB) | Emb warm 3 câu (ms) | ASR warm 3s audio (ms) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `cuda` / `cuda` (fp16=True) | **OK** | 2081.3 | 1562.1 | 1929.5 | 2026.0 | 2069.5 | 15.9 | 11640.4 |
| `cpu` / `cuda` (fp16=True) | **OK** | 3012.2 | 486.7 | 855.0 | 954.0 | 3141.5 | 72.5 | 11817.1 |

## 2. Khuyến nghị cấu hình an toàn cho RTX 2050 4 GB VRAM

- **Cấu hình khuyến nghị mặc định khi chạy production/demo đồng thời cả 2 model:**
  - `EMBEDDING_DEVICE=cpu`
  - `ASR_DEVICE=cuda`
  - `ASR_USE_FP16=true`
- **Lý do:**
  - Khi đặt cả 2 model trên GPU 4 GB, tổng VRAM peak reserved chiếm phần lớn dung lượng 4096 MB (chưa kể VRAM bị Windows Desktop/trình duyệt sử dụng), dễ phát sinh `CUDA OOM` khi nhận audio dài (60–300s) hoặc batch embedding lớn.
  - `PhoWhisper-small` hưởng lợi tốc độ lớn nhất từ GPU `fp16`, trong khi `multilingual-e5-base` chạy CPU chỉ mất vài chục ms cho 1–3 câu truy vấn (và kho 255 câu đã được cache sẵn trong `ai/storage/embeddings/`).
  - Khi chạy batch build lại toàn bộ embedding index offline (`scripts/build_question_embeddings.py`), có thể tạm đặt `EMBEDDING_DEVICE=cuda` để tận dụng GPU.
