# Stress-test Mode

Use this mode when the user asks to grill, challenge, pressure-test, or stress-test a feature, verdict, scope, or commitment. Treat `/grill [feature]` as an alias for this mode. It adapts the grill-me pattern but remains part of `$feature-evaluation`.

## Objective

Expose hidden assumptions, decision dependencies, failure modes, and unresolved trade-offs. Do not produce another review checklist and do not decide for the PO.

## Inputs

Carry forward, when available:

- feature framing and decision under consideration;
- viability verdict and its supporting evidence;
- P1/P2 map;
- Confirmed, Inference, and Unknown findings;
- source ledger; and
- conditions, fallback, and unresolved questions.

Retrieve an answer from available sources before asking the user. Never ask the user to repeat confirmed context.

## Build the decision tree

Identify:

1. **Root decisions:** whether the problem merits action, target outcome, affected cohort, and commitment boundary.
2. **Viability dependencies:** value evidence, feasibility blocker, scope boundary, timing trigger, and cost of inaction.
3. **Safety dependencies:** critical customer or business invariants, state/contract behaviour, detection, recovery, ownership, and approvals.
4. **Derivative decisions:** implementation or rollout choices that depend on earlier answers.

Order questions by:

1. decisions that can reverse the verdict;
2. unanswered P1 controls;
3. dependencies that constrain multiple downstream choices;
4. irreversible or costly commitments;
5. P2s and optimisation details.

## Ask one question per turn

Use:

```markdown
**Câu hỏi:** [One question exposing a decision or assumption]

**Đề xuất của tôi:** [Best current answer, explicitly labelled Confirmed, Inference, or Unknown, with source IDs]

**Vì sao cần hỏi:** [Decision, risk, or downstream branches affected]
```

Then stop and wait for the answer. Do not batch questions.

Ask for a concrete choice, threshold, owner, boundary, or failure policy. Reject vague answers constructively by showing what remains undecidable.

Examples:

- “Giá trị đủ lớn” → ask for the observable outcome, baseline, target or decision threshold, time frame, and owner.
- “Có retry” → ask for the idempotency boundary and unknown-outcome policy.
- “Ops sẽ xử lý” → ask who owns detection, authority, tooling, SLA, and audit trail.
- “Compliance đã align” → ask for the accountable approver, approval scope, and recorded source.

## Resolve conflicts

When an answer conflicts with a source or earlier decision:

```text
Điều này mâu thuẫn với [decision/finding] [Sx]. Nếu giữ câu trả lời mới, [affected verdict/risk/scope] sẽ thay đổi thành [...]. Mình nên cập nhật quyết định nào?
```

Treat each user answer as a new `[Sx]`. Do not silently replace the prior claim.

## Stop

Stop when:

- the viability verdict has no decisive Inference or Unknown;
- every P1 is confirmed, controlled, or refuted;
- major decision-tree branches are resolved;
- conditions, owners, fallback, and revisit triggers are explicit; or
- the user asks to stop.

If the user pauses early, summarise the unresolved root decisions instead of implying completion.

## Handoff

Return:

```markdown
## Kết quả Stress test — [Feature]

### Quyết định đã xác nhận
- [Decision] — [rationale] [Sx]

### Assumption đã thay đổi
- [Before] → [After] [Sx]

### P1/P2 đã xử lý hoặc phát hiện thêm
- [Priority] [flow → risk → control/owner]

### Chưa rõ
- [Unknown and why it still matters]

### Ảnh hưởng tới verdict
- [Keep / change / not yet assessable] — [reason]

### Bước tiếp theo
- Chạy lại `$feature-evaluation` với các nguồn mới [Sx...].
```

Do not silently regenerate the full evaluation. The user must choose to rerun it.
