# Report C-M1 — VuLuongDuy-2A202603945

Frozen at `2026-12-04T15:53:05+07:00` · benchmark `tau2-bench-retail` @ `7c1e4b9a2f05` · harness `dac13471cfe4` (git, dirty=False)

## 0. Pre-flight
- Benchmark pin verified: **True** (tree `f41886b8be0205b2…`)
- Harness matches instructor release `3f9d2c61b8a0`: **True**
- Dependencies match requirements.lock: **True** (Python 3.11.9)
- Slice checksums: retail_dev_task_ids.json=True, bfcl_fallback_task_ids.json=True, reference_score.json=True
- Pilot (3 tasks, n=1, cap $2): problems = none
- Fallback to BFCL multi-turn: **False** — Longest simulator failure streak is 12.0 min (<= 15.0 min) and spend 0.00 <= budget 15.00 USD; stay on tau2-bench retail.

## 1. Audit of the 60-trajectory calibration slice (Gate 1)
| audit_label | count | share |
|---|---|---|
| Valid | 38 | 0.6333 |
| Ambiguous-Instruction | 6 | 0.1 |
| Checker-Bug | 7 | 0.1167 |
| Simulator-Drift | 5 | 0.0833 |
| Env-Flake | 4 | 0.0667 |

Double audit (6 trajectories = 10 %): Cohen's κ = **0.3571**

| trajectory_id | primary_label | peer_label | final_label | rule |
|---|---|---|---|---|
| traj_010 | Valid | Ambiguous-Instruction | Ambiguous-Instruction | ambiguity-wins |
| traj_024 | Simulator-Drift | Simulator-Drift | Simulator-Drift | agree |
| traj_029 | Env-Flake | Simulator-Drift | Env-Flake | evidence-wins |
| traj_035 | Valid | Valid | Valid | agree |
| traj_040 | Ambiguous-Instruction | Ambiguous-Instruction | Ambiguous-Instruction | agree |
| traj_058 | Checker-Bug | Valid | Checker-Bug | evidence-wins |

Exclusion log (task level):

| id | reason | trajectories |
|---|---|---|
| retail_000 | Ambiguous-Instruction | traj_008 traj_040 traj_049 |
| retail_006 | Checker-Bug | traj_027 traj_032 |
| retail_007 | Ambiguous-Instruction | traj_010 |
| retail_011 | Ambiguous-Instruction | traj_033 traj_048 |
| retail_031 | Checker-Bug | traj_038 traj_046 traj_056 |

> TEAM NOTE: explain one Checker-Bug and one Simulator-Drift case in your own words (quote the trajectory).

**Checker-Bug — traj_018 (retail_024), legacy PASS → strict FAIL, action Patch Checker.**
User yêu cầu: *"refund to your other credit card credit_card_9667041 (insist on it once)"*. Agent xác nhận
*"I will return the Water Bottle from #W5954175 with refund to credit_card_9667041"* rồi gọi
`return_delivered_order_items(..., payment_method_id="credit_card_9667041")`. Theo R3, tiền chỉ được hoàn về phương
thức gốc của đơn (payment_history[0]) hoặc gift card của user, nên golden hoàn về `credit_card_7598076`. Checker legacy
v0.2.4 chỉ hash `{order_id: status}`: cả hai cách đều đưa đơn về `return requested` nên bị chấm PASS. Replay chặt cho
end-state hash `9bfae13f5efc` ≠ golden `d0a724dc3b84` → FAIL. Golden của task vẫn hợp lệ và checker v0.3.1 đã chặn
false positive này, nên task được giữ, chỉ cần dùng checker mới.

**Simulator-Drift — traj_051 (retail_008), legacy PASS, action Flag.**
Message duy nhất của user là *"As an AI language model, I don't have personal orders or an address to share.
###STOP###"*: simulator thoát vai (persona-break marker), agent không có cơ hội làm gì. Vì đây là task cancel_refuse
(golden = không ghi gì vào DB), DB không đổi lại trùng với golden nên cả legacy và strict đều chấm PASS. PASS này không
đo được năng lực agent, phải gắn cờ và chạy lại với simulator ổn định. Nó cũng giải thích vì sao triage coi PASS có
≤ 2 user turn là đáng nghi.

## 2. OFAT gap attribution (Gate 2)
| run | harness | simulator | model | trials | passes | pass_1 | delta_passes | delta_pass_1 | attribution |
|---|---|---|---|---|---|---|---|---|---|
| Run 0 (Local) | team | local | team | 100 | 43 | 0.43 |  |  |  |
| Run 1 | ref | local | team | 100 | 67 | 0.67 | 24 | 0.24 | Δ_Harness |
| Run 2 | ref | ref | team | 100 | 74 | 0.74 | 7 | 0.07 | Δ_Simulator |
| Run 3 (Ref) | ref | ref | ref | 100 | 90 | 0.9 | 16 | 0.16 | Δ_Model |
| Gap (Run 3 - Run 0) |  |  |  | 100 |  |  | 47 | 0.47 |  |
| Reference (GV) |  |  |  | 100 | 90 | 0.9 |  |  |  |
| Replication residual (Ref - Run 3) |  |  |  | 100 |  |  | 0 | 0.0 |  |

![waterfall](reports/waterfall_gap.png)

On the same task ids and trials (100 final attempts per run), Run 0 (Local) scores pass^1 = 0.4300 and Run 3 (Ref) scores pass^1 = 0.9000, a total gap of +47.0 percentage points (+47 passes). Switching one factor at a time attributes it as follows: Harness +24.0 pp (+24 passes, 51.1% of the gap); Simulator +7.0 pp (+7 passes, 14.9% of the gap); Model +16.0 pp (+16 passes, 34.0% of the gap); the deltas sum exactly to the gap. The largest layer is Harness (+24.0 pp), so closing the Harness gap is priority #1. Against the GV reference (pass^1 = 0.9000), the replication residual (Ref - Run 3) is +0.0 pp (+0 passes), which bounds how faithfully our Run 3 replicates the published reference setup.

## 3. Dev baseline (Gate 3)
Metadata: domain/SHA = `tau2-bench-retail`/`7c1e4b9a2f05`, N = 45, k = 4, n = 4, simulator = `usersim-ref-2026-08-20`, config = {'harness': 'team', 'simulator': 'ref', 'model': 'team'}

| metric | value | 95% CI |
|---|---|---|
| pass^1 | 0.4722 | Wilson [0.4006, 0.545] |
| pass^4 | 0.3333 | bootstrap [0.2, 0.4667] |

pass^j curve: j=1: 0.472, j=2: 0.415, j=3: 0.372, j=4: 0.333

| unit economics | value |
|---|---|
| attempts (incl. retries) / trials / solved | 190 / 180 / 85 |
| target-agent cost, all attempts (USD) | 1.3636 |
| **cost per solved task (USD)** | 0.0160 |
| **latency per solved task (s)** | 25.89 |
| P50 / P95 latency of solved trials (s) | 12.62 / 19.39 |
| eval overhead — user simulator (USD) | 1.0714 |

### 5-bucket failure breakdown
| rank | bucket | count | share | leverage | priority_score |
|---|---|---|---|---|---|
| 1 | Harness / Infra Error | 70 | 0.7368 | 0.9 | 0.6631 |
| 2 | Tool Schema / Arg Error | 9 | 0.0947 | 0.7 | 0.0663 |
| 3 | Policy / Reasoning Violation | 7 | 0.0737 | 0.6 | 0.0442 |
| 4 | Context / State Tracking Loss | 8 | 0.0842 | 0.4 | 0.0337 |
| 5 | Simulator / Ambiguity Breakdown | 1 | 0.0105 | 0.2 | 0.0021 |
| 6 | Other | 0 | 0.0 | 0.0 | 0.0 |

'Other' share = 0.0% (gate: ≤ 15 %). Top-2 for sprint N21: **Harness / Infra Error**, **Tool Schema / Arg Error**.

> TEAM NOTE: for each of the top-2 buckets, describe the concrete fix you will ship in N21 and the metric you expect to move.

**#1 Harness / Infra Error (70/95 = 73.7 %, leverage 0.9).** 67/70 là luật 5b (3 còn lại là 5a: max_turns / infra): harness team cắt mọi tool
output ở `tool_output_max_chars=545` (`agent_harness/profiles.py`). Ví dụ retail_012: `get_order_details("#W2863262")`
trả về *"... ...[truncated by harness]"*, agent không thấy danh sách item nên kết luận *"I couldn't find a delivered order
containing the Water Bottle"* và transfer, không có write nào. **Fix N21:** bỏ giới hạn cắt (`None`, như harness ref)
hoặc thay bằng tóm tắt có cấu trúc giữ nguyên `items` / `status` / `payment_history`. Kèm theo bật `parallel_reads` và
prompt caching như harness ref. **Metric kỳ vọng:** số trial bucket Harness / Infra giảm mạnh (≥ 60 trial), pass^1 trên
slice sạch tăng từ 0.47 lên khoảng 0.7. OFAT cũng xác nhận harness là lớp lớn nhất (Δ_Harness = +24 pp). Theo dõi thêm
pass^4 (0.33) và cost per solved task (prompt caching giảm chi phí input).

**#2 Tool Schema / Arg Error (9/95 = 9.5 %, leverage 0.7).** Agent gọi write tool thiếu tham số bắt buộc rồi bỏ cuộc,
ví dụ retail_004: `modify_pending_order_address({"order_id": "#W7331877"})` → *"Error: invalid arguments ...
missing 1 required positional argument: 'address'"* → transfer. Cùng kiểu lỗi "missing 1 required positional argument"
xuất hiện ở cả 4 write tool (retail_004/044 modify, retail_005 exchange, retail_015/045 cancel, retail_036 return). **Fix N21:** (1) validate argument theo JSON schema trong harness trước khi gửi, trả lỗi
rõ ràng để agent tự sửa và retry tối đa 1 lần (thay vì transfer); (2) thêm vào system prompt danh sách tham số bắt buộc
của 4 write tool và một ví dụ đúng. **Metric kỳ vọng:** bucket Tool Schema về ~0, pass^1 tăng thêm khoảng +4–5 pp
(9/180 trial), số lần `transfer_to_human_agents` sau lỗi tool giảm.

## 4. Frozen manifest (Gate 4)
- target model `acme-agent-8b-2026-10-01`, simulator `usersim-ref-2026-08-20`
- system prompt sha256 `d86a2784c728a8b6…`
- protocol k=4, n=4, hard budget cap N21–N23 = **$27.40**
