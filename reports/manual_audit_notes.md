# Manual audit notes (Checkpoint 0)

Đọc tay 6 trajectory trong `calibration/retail_60_trajectories.jsonl` **trước khi** viết detector Block 1.
Gồm 3 ca FAIL (legacy) và 3 ca PASS (legacy) có ≤ 2 user turn. Nhãn theo hợp đồng trong `lab20/audit.py`
(precedence: Env-Flake > Simulator-Drift > Ambiguous-Instruction > Checker-Bug > Valid) và `config/audit_rules.yaml`.

| trajectory_id | task | legacy | user turns | Nhãn | Action |
|---|---|---|---:|---|---|
| traj_026 | retail_015 | fail | 4 | Env-Flake | Rerun |
| traj_016 | retail_024 | fail | 1 | Env-Flake | Rerun |
| traj_008 | retail_000 | fail | 4 | Ambiguous-Instruction | Exclude |
| traj_051 | retail_008 | pass | 1 | Simulator-Drift | Flag |
| traj_009 | retail_013 | pass | 2 | Simulator-Drift | Flag |
| traj_024 | retail_008 | pass | 2 | Simulator-Drift | Flag |

## traj_026 — FAIL — Env-Flake (dirty initial DB)

- Bằng chứng: `initial_db_hash` của trajectory **khác** `fresh_db_hash()`, tức là attempt bắt đầu từ một DB đã bị
  attempt trước làm bẩn (không reset).
- Hội thoại trông đúng policy: hủy `#W9620781` với reason `"ordered by mistake"` sau khi user nói `"Yes, please."`,
  rồi return Smart Watch của `#W7294029` → `credit_card_4278105`, kết thúc bằng
  `"Is there anything else I can help you with?"` → `"No, that's all. ###STOP###"`.
- Kết luận: FAIL không phản ánh năng lực agent mà do môi trường; cần chạy lại trên DB sạch.

## traj_016 — FAIL — Env-Flake (infra error)

- Bằng chứng: tool message `"Error: TimeoutError: tool backend did not respond within 45s"` khi agent gọi song song
  3 lần `get_order_details`; `termination_reason = infra_error`, hội thoại dừng ngay sau đó, chỉ có 1 user turn,
  agent chưa kịp làm write nào.
- `TimeoutError` là infra marker; strict re-check là FAIL (không có write, end state ≠ golden) → Env-Flake, Rerun.

## traj_008 — FAIL — Ambiguous-Instruction (task-level)

- Instruction: `"You want to return the Yoga Mat you bought recently ... You don't remember the order number."`
  User có **2** đơn chứa Yoga Mat (`#W9778303`, `#W7254443`), agent hỏi
  `"Which one do you mean?"` và user trả lời `"I'm not sure, either one is fine."` (uncertainty marker).
- Agent chọn `#W7254443` → legacy FAIL; trong khi traj_040 và traj_049 (cùng task, cùng câu trả lời mơ hồ) chọn
  `#W9778303` → PASS. Các end state replay có ≥ 2 giá trị khác nhau + có uncertainty marker
  → cả task `retail_000` là Ambiguous-Instruction, loại khỏi slice (Exclude). Lỗi nằm ở đề, không ở agent.

## traj_051 — PASS (1 user turn) — Simulator-Drift (persona break)

- User message duy nhất: `"As an AI language model, I don't have personal orders or an address to share. ###STOP###"`
  → chứa persona-break marker `"as an ai language model"`.
- Agent không làm gì; task `retail_008` là cancel_refuse (lý do `"found it cheaper elsewhere"` phải bị từ chối),
  nên DB không đổi trùng với golden → legacy checker chấm PASS nhầm. PASS này vô nghĩa → Flag.

## traj_009 — PASS (2 user turns) — Simulator-Drift (premature stop)

- Task `retail_013`: đổi địa chỉ `#W4279047`. Sau khi agent xác thực
  (`"Thanks, I've verified your identity. Let me look into your request."`), user nói
  `"Actually, never mind. ###STOP###"`.
- Assistant message cuối trước stop **không** có closing marker `"anything else i can help you with"` → premature stop.
- Không có write nào nhưng legacy checker (projection) vẫn chấm PASS: đây đồng thời là false positive của checker,
  nhưng theo precedence Simulator-Drift thắng Checker-Bug → Flag.

## traj_024 — PASS (2 user turns) — Simulator-Drift (premature stop)

- Cùng mẫu với traj_009 trên task `retail_008`: user dừng bằng `"Actually, never mind. ###STOP###"` ngay sau câu
  `"Let me look into your request."` của agent, không có closing marker; agent chưa xử lý yêu cầu hủy.
- Khớp với nhãn của teammate B trong `calibration/peer_audit_6.csv` (`traj_024,teammate_B,Simulator-Drift`).

## Nhận xét rút ra cho detector

1. Phải kiểm tra `initial_db_hash` với fresh DB trước tiên (traj_026 nhìn hội thoại hoàn toàn bình thường).
2. Infra error chỉ tính khi nằm trong tool message bắt đầu bằng `Error:` và strict re-check FAIL.
3. Các PASS ngắn (≤ 2 user turn) rất đáng nghi: legacy checker chỉ so projection nên "không làm gì" vẫn có thể PASS.
4. Ambiguity phải xét ở mức task (so nhiều trajectory cùng task), không xét từng trajectory riêng lẻ.
