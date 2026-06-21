# SIC-JS: A Machine-Verifiable Semantic Integrity Schema for Multi-Agent LLM Systems

**Draft Preprint** — Target: arXiv cs.AI  
**Status**: Engineering-validated reference implementation. Scientific A/B validation in progress.  
**Repository**: https://github.com/Endwar116/SIC-JS_3.0 (MIT)  
**Date**: 2026-06-03

---

## Abstract

Multi-agent large language model (LLM) systems face a structural reliability problem: semantic task state is not explicitly governed, and failures—step repetition, reasoning-action mismatch, spurious completion claims—emerge from the absence of any machine-verifiable contract over what an agent is doing, for whom, and on what terms. Existing solutions address adjacent concerns: memory backends (MemGPT/Letta, Mem0, Zep) optimize retrieval and persistence; token-efficiency tools (AgentDropout, AgentPrune) reduce communication overhead; runtime governance frameworks (Microsoft Agent Governance Toolkit, NIST CAISI) target security and compliance. None provides a declarative, schema-validated semantic state record.

We introduce **SIC-JS v3.0** (Semantic Integrity Control JSON Schema), a lightweight, forward-compatible schema that imposes machine-verifiable structure on the semantic state of an LLM agent at every interaction round. SIC-JS v3.0 extends the prior five-primitive *is*-layer (entity, state, relation, event, intent) with a sixth, *ought*-layer primitive—**task**—that formally records task identity, deliverable boundary, lifecycle status, and completion authority. The schema is implemented as a JSON Schema Draft-07 document, validated against a reference Python CLI (220 req/s, 8/8 unit tests, 10,006 fuzz inputs with 0 crashes), a NDJSON streaming server (sequential P50 = 0.097 ms, P99 = 0.192 ms), a SQLite task ledger (9/9 unit tests including race-condition recovery), and a Web Components dashboard (0% XSS bypass across 1,000 adversarial mutations). The full reference implementation is released under MIT at https://github.com/Endwar116/SIC-JS_3.0.

This paper reports the schema design, engineering validation, and known limitations. Companion work addresses adversarial semantic drift measurement (ASDR) and theoretical threshold derivation.

---

## 1. Introduction

The deployment of multi-agent LLM systems in production settings has accelerated, yet their failure rates remain high. Cemri et al. [MAST, 2025] analyzed 1,600+ execution traces across seven frameworks (MetaGPT, ChatDev, HyperAgent, AppWorld, AG2, Magentic-One, OpenManus) and identified 14 recurring failure modes, observing failure rates of 41–87% depending on framework. The three most common failures—step repetition (15.7%), reasoning-action mismatch (13.2%), and failure to recognize termination conditions (12.4%)—share a common root: agents lack a persistent, externally-verifiable record of what they are doing and when they are done.

Laban et al. [2025] demonstrate that LLMs exhibit an average 39% performance degradation across six generation tasks in multi-turn settings relative to single-turn performance, with degradation appearing in as few as two conversational turns. Context Rot studies (Chroma, 2025) show 20–50% accuracy drops as input length grows from 10k to 100k+ tokens across 18 frontier models. These findings suggest that the problem is not merely one of model capability but of information architecture: how semantic state is represented, validated, and carried across interaction boundaries.

Existing tooling occupies three distinct layers:

- **Memory and persistence** (MemGPT/Letta, Mem0, Zep, LangGraph checkpointers): These systems optimize information retrieval across sessions but do not impose formal structure on what *type* of information is being stored or whether it is semantically valid.
- **Token efficiency** (AgentTaxo [Wang et al., ICLR 2025], AgentDropout [Wang et al., ACL 2025], AgentPrune): These tools reduce communication overhead in multi-agent topologies but do not address task-level semantic integrity.
- **Runtime governance** (Microsoft Agent Governance Toolkit [2026], Governance-as-a-Service [arXiv:2508.18765], NIST CAISI [2026], OWASP Agentic Top 10 [2025]): These frameworks target security, compliance, and risk at the infrastructure and access-control layer, not the semantic-state layer.

**The missing layer** is a declarative, machine-verifiable contract over the semantic state of an agent's current task: what it is doing, what deliverable defines completion, who authorized the task, and what lifecycle status it currently holds. Without this contract, multi-agent systems cannot systematically detect or prevent the failure modes that MAST enumerates.

This paper presents **SIC-JS v3.0**, a JSON Schema-based specification addressing this gap. Our contributions are:

1. A formal six-primitive semantic state schema with an explicit *is/ought* type distinction (§3);
2. A task governance primitive (task) that introduces deliverable-bounded lifecycle tracking with bilateral completion authority (§3.3);
3. A five-category semantic drift taxonomy (T-DRIFT) mapping known agent failure patterns to schema-level violations (§3.4);
4. An engineering validation suite with reproducible benchmarks across five dimensions (§4);
5. An open-source reference implementation with JSON Schema, CLI validator, NDJSON streaming server, SQLite persistence layer, and Web Components dashboard (§4.6).

We explicitly *do not* claim that SIC-JS prevents semantic failures in production; that claim would require controlled A/B comparison experiments that are currently resource-constrained. We claim that SIC-JS defines the schema layer at which such governance becomes possible, and that the engineering implementation is sound.

---

## 2. Related Work

### 2.1 Multi-Agent Failure Characterization

The MAST benchmark [Cemri et al., 2025, arXiv:2503.13657, NeurIPS 2025 Datasets & Benchmarks] provides the most comprehensive empirical failure taxonomy for multi-agent LLM systems: 14 failure modes across three categories (specification/system-design issues, inter-agent misalignment, and task verification failures), with an inter-annotator agreement of κ = 0.88. The top failure modes—reasoning-action mismatch, step repetition, and unrecognized termination—are precisely the modes that explicit task state management is designed to prevent.

Agent Drift [Rath, 2026, arXiv:2601.04170] defines semantic, coordination, and behavioral drift and proposes the Agent Stability Index (ASI) across twelve dimensions, noting that drift becomes statistically detectable only after 20–100+ interactions.

### 2.2 Context Degradation

The "Lost in the Middle" phenomenon [Liu et al., TACL 2024, arXiv:2307.03172] established that LLMs attend preferentially to context at the beginning and end of inputs, with up to ~30% accuracy loss for mid-context relevant information. Laban et al. [2025, arXiv:2505.06120, COLM 2025] extend this to conversational settings, showing 39% average degradation across 200,000+ simulated conversations. Context Rot studies [Chroma, 2025] observe this degradation appears robustly around 300–400k tokens for 1M-context models.

Contextual Memory Virtualisation (CMV) [arXiv:2602.22402, 2026] addresses the token cost of this problem through structurally lossless trimming, achieving ~20% average reduction (up to 86%) with break-even around 10 turns under prompt caching. SIC-JS occupies a complementary role: CMV manages token volume; SIC-JS governs semantic content validity.

### 2.3 Memory and State Persistence

MemGPT/Letta [Packer et al., 2023] introduce an operating-system metaphor for LLM memory with core, archival, and recall tiers. Mem0 [vendor, 2025] provides user/session/agent-scoped memory with episodic and semantic layers. Zep/Graphiti [vendor, 2025] uses temporal knowledge graphs for session-persistent memory. LangGraph checkpointers [LangChain, 2025] enable crash-resume and time-travel debugging through persistent thread state.

These systems share an architectural property: they optimize for information availability (retrieval recall, persistence) rather than for information validity (whether the stored state is semantically well-formed, authorized, and current). SIC-JS targets the validity layer that these systems presuppose but do not enforce.

### 2.4 Agent Governance

The Microsoft Agent Governance Toolkit [Microsoft, April 2026] and Governance-as-a-Service framework [arXiv:2508.18765] address runtime security: prompt injection, unauthorized tool access, and policy compliance. NIST's CAISI initiative [2026] and OWASP's Agentic AI Top 10 [2025] define emerging standards for agent security and risk. These frameworks operate at the access-control and policy layer; they define what agents are *permitted* to do, not the formal structure of what they are *currently doing* and whether that state is semantically valid.

No existing standard specifies a machine-verifiable semantic state record format for LLM agent interactions. SIC-JS addresses this gap.

---

## 3. SIC-JS v3.0 Schema Design

### 3.1 Overview and Design Philosophy

SIC-JS v3.0 is specified as a JSON Schema Draft-07 document that defines the valid structure of a single-round semantic state record for an LLM agent. Records are intended to be emitted at each interaction round, forming an append-only chain linked via SHA-256 prefix hashing. The schema is self-contained, model-agnostic, and language-neutral.

The design is guided by two principles: (1) *minimal footprint*—the schema captures the minimum information necessary for external validation of semantic integrity; and (2) *is/ought separation*—the schema explicitly distinguishes descriptive state (*is*: what the agent is doing) from prescriptive state (*ought*: what the agent is committed to delivering).

The schema enforces `additionalProperties: false` at all object levels, preventing schema extension by downstream implementors without explicit version upgrade.

### 3.2 The Six Primitives

SIC-JS v3.0 extends the five-primitive v2.0 *is*-layer with one *ought*-layer primitive:

**Static Triad (non-nullable; *is* layer)**

| Primitive | Answers | Stability | Type |
|-----------|---------|-----------|------|
| `entity` | Who is acting? | High | is |
| `state` | What is currently true? | Medium | is |
| `relation` | What external anchors exist? | High | is |

**Dynamic Dyad (nullable; *is* layer)**

| Primitive | Answers | Stability | Type |
|-----------|---------|-----------|------|
| `event` | What happened this round? | Low | is |
| `intent` | Why is this action being taken? | Medium | is |

**Persistent Goal Primitive (optional; *ought* layer)**

| Primitive | Answers | Persistence | Type |
|-----------|---------|-------------|------|
| `task` | What should be delivered, by whom, under what conditions? | Cross-session | ought |

The *is/ought* distinction is architecturally significant. The five *is*-primitives are snapshots: they describe the current state of the agent and its context, and they expire at session boundary. The *task* primitive is a commitment: it persists across sessions until explicitly resolved, and its resolution requires external confirmation. This distinction mirrors the classical philosophical separation between descriptive and normative propositions, here applied as a schema type system.

The persistence hierarchy follows from this distinction: `task > round > entity > relation > state > event/intent`. Top-level placement of `task` in the schema expresses this priority.

### 3.3 The Task Primitive

The `task` primitive is the primary contribution of SIC-JS v3.0. It introduces five required fields and three optional fields:

**Required fields:**
- `id`: Series-Serial identifier matching `^([A-Z]+-)?[A-Z]{1,2}-[1-9][0-9]{0,2}$` (e.g., `A-1`, `DD-P-3`). The regex enforces human-readable, collision-resistant identifiers at most 6–9 characters. The identifier is immutable once assigned.
- `title`: Human-readable task label (non-empty string).
- `deliverable`: The objective completion criterion. This is the *sole* arbiter of whether a task is complete—no interpretation, no agent self-assessment, no embedding similarity. The field is mandatory and must be non-empty at creation time.
- `status`: Membership in the closed set {`pending`, `in_progress`, `completed`, `dismissed`, `archived`}. `completed` and `dismissed` are terminal states; `archived` is recoverable.
- `created_round`: The round at which the task was created, immutable, bounded by `[1, current_round]`.

**Optional fields:** `owner`, `priority` ∈ {P0, P1, P2}, `time_horizon` ∈ {short, medium, long}.

**Bilateral completion authority.** The `completed` status is not a unilateral agent decision. However, this constraint is enforced at the *application layer* (PTGR behavioral protocol), not within the JSON Schema itself—the JSON Schema validates only that `status` is a member of the legal enum. PTGR requires that any transition to `completed` be accompanied by explicit confirmation from the designated human authority (the *Protocol Seeder*), with an objective deliverable match as the criterion. Agents that write `status: "completed"` without satisfying the PTGR confirmation protocol are in behavioral violation of the governance layer, even if the record passes schema validation. This two-layer design is intentional: the schema defines *what states are formally valid*; the protocol defines *what authority is required to reach them*. This layered approach directly targets the MAST failure mode of *spurious task completion*.

**Five-state lifecycle.** The state machine is a closed set [FROZEN] that cannot be extended without schema version upgrade:

```
pending → in_progress → completed (terminal)
pending/in_progress → dismissed (terminal, governance-triggered)
pending/in_progress → archived (recoverable)
archived → pending/in_progress (via reinstatement)
```

**Pre-execution check (PTGR v0.5).** The schema is complemented by a behavioral protocol (PTGR—Persistent Task Governance Runtime) that requires agents to perform a three-step pre-execution verification before acting on any task: (1) verify that the task version and rationale match the most recent IDDP inbox entry; (2) confirm task state validity against the persistent ledger; (3) confirm that all upstream dependency tasks have reached `completed` or `archived`. This three-layer protocol addresses the T-DRIFT-5 failure mode (task version confusion in multi-agent settings).

### 3.4 T-DRIFT: Semantic Drift Taxonomy

SIC-JS v3.0 defines five semantic drift failure patterns that schema enforcement is designed to prevent:

| ID | Name | Severity | System Defense |
|----|------|----------|----------------|
| T-DRIFT-1 | task_id mutation | Critical | JSON Schema: regex pattern enforces format; Application: ledger rejects overwrites |
| T-DRIFT-2 | deliverable semantic drift | High | Application: `deliverable` is the immutable completion criterion |
| T-DRIFT-3 | spurious completion | Critical | PTGR: bilateral completion authority; JSON Schema: terminal state is valid enum value |
| T-DRIFT-4 | orphan task | Medium | Application: persistent ledger enforces full history retention |
| T-DRIFT-5 | task version confusion | Critical | PTGR: pre-execution check (v0.5); Application: IDDP `supersedes` field |

*Defense layer notation: "JSON Schema" = enforced by `sic-js-schema-v3.0.json`; "Application" = enforced by SQLite ledger; "PTGR" = enforced by behavioral protocol at runtime. Schema validation alone is necessary but not sufficient for semantic integrity.*

T-DRIFT-5 was discovered empirically during multi-agent distillation experiments: two independent reconstruction agents assigned conflicting task identifiers to the same semantic entity because no shared persistent ledger was consulted. This field observation validates the architecture decision to require ledger-backed uniqueness enforcement.

### 3.5 JSON Schema and Forward Compatibility

The canonical schema is `sic-js-schema-v3.0.json` (SHA-256: `d9835f7fb37f70b69290140c49f8729b6fb247092f933e00d5f7d34817fcbfbb`, provisional—verify against final `$id`-updated version in repository), implemented in JSON Schema Draft-07 with `if/then` constraints for version-conditional validation.

**Forward compatibility policy:**
- A v2.0 record (no `task` field) is valid under the v3.0 validator.
- A v3.0 record without `task` is valid (system audit or behavioral record).
- A v2.0 record containing a `task` field is rejected.
- The `sic_version` field must equal `"3.0"` when a `task` object is present.

This policy preserves interoperability with existing v2.0 deployments while allowing gradual adoption of task governance.

### 3.6 Schema Fields Summary

SIC-JS v3.0 defines 28 leaf fields total:

| Category | Fields | Count |
|----------|--------|-------|
| Top-level scalars | `sic_version`, `round` | 2 |
| `entity` sub-fields | `name`, `model`, `origin`, `created_at` | 4 |
| `state` sub-fields | `context`, `current_action`, `pending[]`, `tone` | 4 |
| `relation` sub-fields | `user`, `anchor_memory`, `linked_entities[]`, `upstream` | 4 |
| `event` sub-fields | `timestamp`, `description`, `trigger` | 3 |
| `intent` sub-fields | `user_intent`, `system_intent`, `core_question` | 3 |
| `task` sub-fields (v3.0) | `id`, `title`, `deliverable`, `status`, `created_round`, `owner`, `priority`, `time_horizon` | 8 |
| **Total** | | **28** |

A `null` value for `state.current_action` is valid (signaling a *semantic rupture* event—forced session termination) but triggers a validator warning rather than rejection, preserving honest record-keeping over clean-failure suppression.

---

## 4. Engineering Validation

We report five engineering validation experiments conducted on the reference implementation. All experiment code, data, and reports are available in the repository under `experiments/`.

> **[EXPERIMENTAL SCOPE]** The following results are engineering validation of the reference implementation—they confirm that the schema, validator, and associated tools behave correctly under specified conditions. They do not constitute scientific evidence that deploying SIC-JS improves agent task completion rates; that claim requires controlled A/B experiments not yet conducted (see §5).

### 4.1 Schema Validator (FS-B-1)

We implemented a Python CLI validator (`sic_validate.py`) using the `jsonschema` library against the canonical JSON Schema. The validator was subjected to:

- **8 unit tests** covering: v2.0 without task (PASS), v3.0 with valid task (PASS), `current_action: null` (WARN + semantic_rupture flag, not REJECT), v2.0 with task (REJECT), empty `deliverable` (REJECT), prefixed task ID (PASS), invalid `status` (REJECT), `created_round > round` (REJECT).
- **10,006 fuzz inputs** generated via property-based testing: random JSON objects with varying schema structure, boundary values, and adversarial field combinations.

**Results [VERIFIED]:** 8/8 unit tests pass. 0 crashes on 10,006 fuzz inputs. 99.7% of random inputs correctly rejected. Throughput: 220 req/s on commodity hardware (single-threaded Python).

### 4.2 NDJSON Streaming Server (FS-B-2)

We implemented an asynchronous streaming server (`server_async.py`) using FastAPI and Uvicorn that emits SIC-JS v3.0 records as NDJSON over HTTP. Each emitted record is validated against the schema before transmission; invalid records are rejected server-side.

**Sequential benchmark (1,000 requests):**
- P50: 0.097 ms | P95: 0.123 ms | P99: 0.192 ms | σ: 0.024 ms

**Concurrent benchmark (10 connections, asyncio):**
- P99: 7.5 ms (< 16 ms target; representative of typical dashboard deployments)

**Concurrent benchmark (100 connections, asyncio):**
- P50: 1.097 ms | P95: 209 ms | P99: 84 ms

**Results [VERIFIED]:** Sequential P99 = 0.192 ms establishes the schema validation overhead as sub-millisecond under sequential load. Concurrent P99 = 84 ms reflects asyncio event-loop queuing under 100 simultaneous connections, not schema validation cost; production deployments requiring >10 concurrent streams would require multi-worker or Go/Rust reimplementation (noted as a known limitation). Chaos test (50 forced disconnections): server survived, post-chaos TTFB = 0.441 ms.

**Interpretation:** The 0.097 ms P50 sequential latency means that SIC-JS schema validation adds negligible overhead to agent interaction cycles in realistic deployment conditions where interactions are measured in seconds.

### 4.3 SQLite Task Ledger (FS-B-3)

We implemented a persistent task ledger (`sic_ledger.py`) backed by SQLite with WAL mode, enforcing task_id uniqueness at the database level and lifecycle transition validity at the application level.

**Test scenarios:**
- Concurrent write stress (100 threads): integrity maintained
- Exhaustive state machine transitions (25 paths): only valid transitions accepted
- Race condition injection: threading.Lock + WAL mode resolved all concurrent access conflicts
- Corruption recovery: valid recovery behavior confirmed

**Results [VERIFIED]:** 9/9 test scenarios pass, including the race condition scenario that initially failed without threading controls. The ledger correctly prevents duplicate task_id insertion (database-level UNIQUE constraint), enforces valid state transitions, and preserves dismissed/completed task records immutably.

### 4.4 Web Components Dashboard (FS-B-4)

We implemented three Web Components (`<sic-task>`, `<sic-state>`, `<sic-entity>`) consuming NDJSON stream from the FS-B-2 server, plus a full dashboard (`dashboard.html`).

**Benchmark (10,000 task cards):**
- Memory growth factor: 1.07 (linear; no memory leak detected)
- DOM construction for 1,000 tasks, P99: 1.09 ms
- End-to-end pipeline TTR for 1,000 tasks, P99: 15.06 ms
- Update rate: 175 updates/sec

**Results [VERIFIED]:** Linear memory growth confirms absence of memory leaks under sustained load. DOM construction P99 of 1.09 ms validates the schema-as-stable-renderer-key optimization: task_id immutability enables O(1) node location in the virtual DOM tree without full-tree scanning.

### 4.5 Security Validation (FS-B-5)

We implemented an input sanitization layer (`sic_sanitizer.py`) and subjected it to an adversarial battery of 1,000 XSS mutation vectors plus 20 legitimate inputs.

**Results [VERIFIED]:**
- XSS bypass rate: 0% (1,000/1,000 mutations neutralized; 439 intercepted, 561 rendered harmless post-mutation)
- False positive rate: 0% (20/20 legitimate inputs passed)
- Throughput: 24,755 validation operations/sec

These results establish that SIC-JS records can be safely rendered in browser environments without DOM injection risks under the tested attack surface.

### 4.6 Integration and Repository

All five validation suites are integrated into `integration_test.sh` (6 functional tests + 6 integrity checks = 12/12 pass). The reference implementation is publicly available at https://github.com/Endwar116/SIC-JS_3.0 under MIT license, comprising 75 files and 9,188 lines across: canonical specification (`spec/`), JSON Schema (`packages/core/schema/`), CLI validator (`packages/core/validator/`), SQLite ledger (`packages/core/persistence/`), async streaming server (`packages/server/`), Web Components dashboard (`packages/developer-sdk/`), experimental data (`experiments/`), and documentation (`docs/`).

### 4.7 Adversarial Semantic Drift Detection (ASDR — Preview)

Complementary to the schema itself, ASDR (Adversarial Semantic Drift Replayer) is a three-component drift scoring tool that consumes SIC-JS records and computes a composite risk score S = f(S_stat, S_struct, S_evasion). In a reference scenario involving a five-step multi-agent trace with introduced access inconsistency, ASDR detected a phase breach (S = 2.8651 > protocol anchor S★ = 2.76) driven by S_evasion—an intent-layer signal that embedding-distance metrics would not have flagged, because the surface text remained semantically proximate while the intent structure diverged. Full experimental methodology, independent reproduction results (22/22 unit tests, 14/14 validation checks), and threshold derivation are reported in a companion paper [in preparation].

---

## 5. Limitations and Discussion

### 5.1 Engineering Validation ≠ Scientific Validation [EXPLICIT SCOPE]

The results reported in §4 are engineering benchmarks: they confirm that the implementation is correct, stable, and performant. They do not constitute scientific evidence that deploying SIC-JS improves agent task completion rates, reduces semantic drift in production, or provides measurable benefit relative to systems without schema governance.

Establishing that claim requires controlled A/B experiments: equivalent agent workloads run with and without SIC-JS governance, with task completion accuracy as the primary outcome measure. Such experiments are resource-constrained and are planned as follow-on work. Readers should not interpret the engineering validation results as evidence for the scientific hypothesis.

### 5.2 Short-Task Overhead Penalty

SIC-JS governance carries a non-zero overhead: schema validation latency (~0.1 ms per round), JSON record generation, and ledger writes. For short tasks (fewer than approximately 3–8 interaction rounds), this overhead is unlikely to be offset by failure-prevention benefits. SIC-JS is designed for sustained, multi-session, high-stakes agent tasks where the cost of semantic drift—incorrect completion claims, orphaned tasks, version confusion—exceeds the governance overhead. Single-turn or very short interactions are not the intended deployment context.

### 5.3 Empirically Unverified Claims [CLAIMED]

The following elements of the SIC-JS framework have theoretical justification but have not been empirically validated:

- **Task primitive drift rate**: No controlled experiment has yet measured the rate at which multi-agent systems produce inconsistent task states when SIC-JS is absent versus present. This is the central scientific hypothesis of the framework (R-4 in the internal roadmap).
- **S★ as protocol anchor**: The SIC-JS framework uses S★ = 2.76 as a soft threshold in the companion ASDR tool. This value is derived from information-theoretic principles and is treated as a tunable protocol anchor, not a natural constant. Empirical calibration across model families has not been completed.
- **Cross-session persistence claims**: The behavioral protocol (PTGR) makes claims about session continuity that depend on persistent ledger deployment; these claims have been validated in single-session engineering tests but not in extended production deployments.

### 5.4 Scope Boundaries

SIC-JS v3.0 does not address:
- LLM hallucination at the generation level
- Tool use authorization (addressed by governance frameworks such as Microsoft's)
- Memory retrieval quality (addressed by Mem0, Letta, Zep)
- Token budget optimization (addressed by AgentDropout, AgentPrune)

SIC-JS is precisely scoped to the semantic-state validity layer: whether the agent's declared state is well-formed, authorized, and current.

---

## 6. Conclusion

We have presented SIC-JS v3.0, a JSON Schema-based specification for machine-verifiable semantic task state in multi-agent LLM systems. The schema introduces six semantic primitives with an explicit *is/ought* type distinction, a task governance primitive with bilateral completion authority, and a five-category semantic drift taxonomy. An engineering-validated reference implementation is publicly available under MIT license.

The gap SIC-JS fills is architectural: existing systems address memory persistence, token efficiency, and runtime security, but none imposes a machine-verifiable contract over the semantic content of an agent's current task. Multi-agent failure taxonomies (MAST: 41–87% failure rates; top failures being reasoning-action mismatch and unrecognized termination) point to precisely this layer.

The most important limitation is equally architectural: SIC-JS defines the layer at which semantic governance can occur, but engineering validation of the schema is not scientific evidence that the governance is effective. Controlled A/B experiments measuring task completion rates with and without SIC-JS governance remain the critical next step.

The schema, reference implementation, and experimental data are available at https://github.com/Endwar116/SIC-JS_3.0. The companion paper on adversarial semantic drift detection (ASDR) reports empirical drift measurement methodology and independent reproduction results.

---

## References

[1] Cemri, M., et al. "MAST: Multi-Agent System Testing." arXiv:2503.13657, 2025. (NeurIPS 2025 Datasets & Benchmarks)

[2] Laban, P., Hayashi, H., Zhou, Z., & Neville, J. "LLMs Get Lost In Multi-Turn Conversation." arXiv:2505.06120, 2025. (COLM 2025)

[3] Liu, N.F., et al. "Lost in the Middle: How Language Models Use Long Contexts." TACL, 2024. arXiv:2307.03172

[4] Wang, Q., et al. "AgentTaxo: A Taxonomy of Token Distribution in Multi-Agent LLM Systems." ICLR 2025 FM-Wild Workshop.

[5] Wang, Y., et al. "AgentDropout: Dynamic Agent Elimination for Token-Efficient Multi-Agent Collaboration." ACL 2025 (Long Paper).

[6] Rath, S. "Agent Drift: Measuring Semantic and Behavioral Instability in Long-Running LLM Agents." arXiv:2601.04170, 2026.

[7] Gao, B., et al. "CachedAttention: Accelerating LLM Inference with Cached KV Caches." USENIX ATC 2024.

[8] "Contextual Memory Virtualisation: DAG-Based State Management and Structurally Lossless Trimming for LLM Agents." arXiv:2602.22402, 2026.

[9] Khalid, S., et al. "ERGO: Entropy-guided Resetting for Generation Optimization in Multi-turn Language Models." arXiv:2510.14077, 2025.

[10] "Governance-as-a-Service: A Multi-Agent Framework for AI System Compliance and Policy Enforcement." arXiv:2508.18765.

[11] Microsoft. "Introducing the Agent Governance Toolkit: Open-source Runtime Security for AI Agents." Microsoft Open Source Blog, April 2026.

[12] Packer, C., et al. "MemGPT: Towards LLMs as Operating Systems." arXiv:2310.08560, 2023.

[13] Chroma. "Context Rot: How Increasing Input Tokens Impacts LLM Performance." Technical Report, 2025.

[14] OWASP. "Agentic AI Top 10." December 2025.

[15] NIST. "CAISI: AI Agent Standards Initiative." February 2026.

---

*Correspondence: Andwar Cheng (安安), Protocol Seeder, IMCC.  
Repository: https://github.com/Endwar116/SIC-JS_3.0  
ASDR companion work: https://github.com/Endwar116/adversarial-semantic-drift*
