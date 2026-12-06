# Báo cáo Benchmark đối chứng ASR trên thuật ngữ IT song ngữ Việt–Anh

- **Thời điểm đo:** 2026-12-06 09:20 UTC
- **Tệp thử nghiệm:** Âm thanh thực tế ~18s (có tiếng quạt nền + 4 thuật ngữ IT: `Index`, `MySQL`, `SELECT`, `INSERT`; tệp cá nhân không commit lên Git).
- **Gợi ý từ vựng (`initial_prompt`):** `Index, MySQL, SELECT, INSERT`

## 1. Bảng so sánh tổng hợp (RTX 2050 4 GB VRAM, `fp16=True`)

| Mô hình | Chế độ `initial_prompt` | Khớp thuật ngữ IT | `segments[0].end_sec` | Độ trễ warm (ms) | VRAM Peak Reserved (MB) | Hallucination ở đuôi |
|---|---|---:|---:|---:|---:|---|
| `vinai/PhoWhisper-small` | Không prompt | **0/4** | `18.112` | 1392.9 | 856.0 | Không |
| `vinai/PhoWhisper-small` | Có `initial_prompt` | **0/4** | `18.112` | 2034.5 | 856.0 | Không |
| `openai/whisper-small` | Không prompt | **3/4** | `11.15` | 1655.3 | 856.0 | Không |
| `openai/whisper-small` | Có `initial_prompt` | **2/4** | `11.15` | 1602.7 | 856.0 | Không |
| `openai/whisper-medium` | Không prompt | **4/4** | `11.15` | 2965.0 | 2366.0 | Không |
| `openai/whisper-medium` | Có `initial_prompt` | **1/4** | `4.15` | 1386.3 | 2366.0 | Không |

## 2. Chi tiết Transcript đầu ra từng mô hình

### `vinai/PhoWhisper-small` (VRAM Peak Reserved: `856.0 MB`)
- **Không prompt** (1392.9 ms | Index: MISS, MySQL: MISS, SELECT: MISS, INSERT: MISS):
  - `transcript`: `email giống như là một lục sách giúp câu lệnh smith tìm nhanh hơn nhưng tạo nhiều quá sẽ làm chậm israel và tốn bộ nhớ.`
  - `normalized_transcript`: `email giống như là một lục sách giúp câu lệnh smith tìm nhanh hơn nhưng tạo nhiều quá sẽ làm chậm israel và tốn bộ nhớ.`
- **Có `initial_prompt`** (2034.5 ms | Index: MISS, MySQL: MISS, SELECT: MISS, INSERT: MISS):
  - `transcript`: `theo em thì indyash trong maya vuông giống như là một lục sách giúp câu lệnh sir alex tìm nhanh hơn nhưng tạo nhiều quá sẽ làm chậm in sợt và tốn bộ nhớ.`
  - `normalized_transcript`: `theo em thì indyash trong maya vuông giống như là một lục sách giúp câu lệnh sir alex tìm nhanh hơn nhưng tạo nhiều quá sẽ làm chậm in sợt và tốn bộ nhớ.`

### `openai/whisper-small` (VRAM Peak Reserved: `856.0 MB`)
- **Không prompt** (1655.3 ms | Index: MISS, MySQL: OK, SELECT: OK, INSERT: OK):
  - `transcript`: `Theo em thì Indies trong MySQL giống như là một luật sách giúp câu lệnh SELECT tìm nhanh hơn. Nhưng tạo nhiều quá sẽ làm chậm insert và tóm bộ nhớt.`
  - `normalized_transcript`: `Theo em thì Indies trong MySQL giống như là một luật sách giúp câu lệnh SELECT tìm nhanh hơn. Nhưng tạo nhiều quá sẽ làm chậm insert và tóm bộ nhớt.`
- **Có `initial_prompt`** (1602.7 ms | Index: MISS, MySQL: OK, SELECT: MISS, INSERT: OK):
  - `transcript`: `Theo em thì INS trong MySQL giống như là một lục sách giúp câu lệnh SELEX tìm nhanh hơn. Nhưng tạo nhiều quá sẽ làm chậm insert và tốn bộ nhớt.`
  - `normalized_transcript`: `Theo em thì INS trong MySQL giống như là một lục sách giúp câu lệnh SELEX tìm nhanh hơn. Nhưng tạo nhiều quá sẽ làm chậm insert và tốn bộ nhớt.`

### `openai/whisper-medium` (VRAM Peak Reserved: `2366.0 MB`)
- **Không prompt** (2965.0 ms | Index: OK, MySQL: OK, SELECT: OK, INSERT: OK):
  - `transcript`: `Theo em thì index trong MySQL giống như là một luật sách giúp câu lệnh select tìm nhanh hơn Nhân tạo nhiều quá sẽ làm chậm insert và tốn bộ nhớt`
  - `normalized_transcript`: `Theo em thì index trong MySQL giống như là một luật sách giúp câu lệnh select tìm nhanh hơn Nhân tạo nhiều quá sẽ làm chậm insert và tốn bộ nhớt`
- **Có `initial_prompt`** (1386.3 ms | Index: MISS, MySQL: MISS, SELECT: MISS, INSERT: OK):
  - `transcript`: `Nhân tạo nhiều quá sẽ làm chậm insert và tốn bổ nhớt`
  - `normalized_transcript`: `Nhân tạo nhiều quá sẽ làm chậm insert và tốn bổ nhớt`

