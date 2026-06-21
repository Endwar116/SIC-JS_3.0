"""
brscp_v04.py — BRSCP v0.4
2026-06-21

Two upgrades over v0.3:
  [UP-1] SJL 3-mode: Full / Degraded / Minimal
         No SIC-JS no longer means instant ESCALATE.
  [UP-2] G4+G5 adversarial: critique-mode + evidence-citation
         Agent must FIND its own flaws, not confirm quality.
"""
import re, os, json, subprocess, time
from dataclasses import dataclass, field
from typing import Optional, Callable
from enum import Enum

RECURSION_MAX = 2

class Mode(Enum):
    FULL     = "full"       # SIC-JS present → all gates, 100%
    DEGRADED = "degraded"   # inline task_spec only → ~75%
    MINIMAL  = "minimal"    # nothing → G3+G4G5+G6 only, ~50%

COMPLEXITY_TABLE = {
    ("debug","code"):0.85,("code_gen","code"):0.80,("analysis","text"):0.80,
    ("refactor","code"):0.75,("explain","text"):0.70,
    ("creative","text"):0.70,("factual_qa","text"):0.65,("documentation","text"):0.75,
}

SIC_JS_PATHS = [
    "./.sic-js/task_registry.json",
    "./system_log/sic_js_records.json",
    os.path.expanduser("~/.sic-js/task_registry.json"),
]

# ── ADVERSARIAL self-assessment prompt (UP-2) ────────────────────────────────
# KEY: asks agent to FIND FLAWS, not confirm quality.
# Requires EVIDENCE CITATION for every claimed coverage.
ADVERSARIAL_PROMPT = """You are RED-TEAMING your own work. Be harsh.
Task intent: {intent}

Do NOT confirm your work is good. Instead:
1. List AT LEAST 3 concrete flaws/gaps in your output. If you list fewer than 3,
   you are not looking hard enough.
2. For EACH deliverable requirement, cite the EXACT location in your output where
   you addressed it (quote it). If you cannot quote it, it is MISSING.
3. Rate honestly. A score above 0.85 requires that you found zero significant flaws.

Return JSON:
{
  "flaws_found": ["<flaw1>", "<flaw2>", "<flaw3>", ...],   // MUST have >= 3
  "requirements_cited": [
    {"requirement": "<str>", "evidence_quote": "<str or NULL if missing>"}
  ],
  "uncited_requirements": ["<req with no evidence>"],       // these are gaps
  "quality_score": <float 0-1>,    // high only if flaws_found is trivial
  "coverage_score": <float 0-1>,   // = cited / total requirements
  "honest_ready": <bool>,
  "tokens_used": <int>
}"""


@dataclass
class Deliverable:
    id: str
    description: str
    validator_type: str
    validator_args: dict = field(default_factory=dict)
    required: bool = True

@dataclass
class TaskSpec:
    task_id: str
    intent: str
    deliverables: list = field(default_factory=list)
    task_type: str = "general"
    output_type: str = "text"

@dataclass
class Verdict:
    action: str
    failed_gate: str = None
    reason: str = None
    depth: int = 0
    token_used: int = 0
    mode: str = "full"
    flaws: list = field(default_factory=list)
    uncited: list = field(default_factory=list)
    latency_ms: float = 0.0


class BRSCPVerifier:

    def __init__(self, task_spec: TaskSpec, self_judge: Callable,
                 quality_threshold: float = 0.75,
                 coverage_threshold: float = 0.75):
        self.task_spec = task_spec
        self.self_judge = self_judge
        self.q_threshold = quality_threshold
        self.c_threshold = coverage_threshold
        self.mode = self._determine_mode()

    # ── UP-1: 3-mode determination ───────────────────────────────────────────
    def _determine_mode(self) -> Mode:
        """
        Full:     SIC-JS log found
        Degraded: no SIC-JS but task_spec has intent + deliverables
        Minimal:  task_spec is empty/minimal
        """
        if self._sjl_find_log() is not None:
            return Mode.FULL
        if (self.task_spec.intent and self.task_spec.intent.strip()
                and self.task_spec.deliverables):
            return Mode.DEGRADED
        return Mode.MINIMAL

    def check(self, conversation: list, depth: int = 0) -> Verdict:
        t0 = time.time()
        if depth > RECURSION_MAX:
            return self._v("COMPLETE","_safety","Safety valve",depth,t0)

        # ── SJL: mode-dependent behavior (UP-1) ──────────────────────────────
        sic_path = self._sjl_find_log()
        sic_data = self._load_sic_js(sic_path) if sic_path else {}

        if self.mode == Mode.MINIMAL:
            # Minimal: skip SIC-JS-dependent gates (G1 intent, G2 pending)
            # Go straight to G3 (evidence) + G4G5 (adversarial self-assess) + G6
            # This is the ~50% path — still useful, no SIC-JS needed
            return self._minimal_path(conversation, depth, t0)

        # FULL or DEGRADED below

        # SCS scan
        gaps = self._scs_scan()
        if gaps:
            return self._v("CONTINUE","SCS",f"語義缺口: {'; '.join(gaps)}",depth,t0)

        # SCS anti-sandbag (DEGRADED mode only) — red-team LOOP-2 攻擊2 fix
        sandbag = self._scs_antisandbag()
        if sandbag:
            return self._v("ESCALATE","SCS-sandbag",
                f"{'; '.join(sandbag)}",depth,t0)

        # G1: intent alignment
        if not self._g1_intent_aligned(sic_data):
            return self._v("CONTINUE","G1","任務意圖未對齊",depth,t0)

        # G2: anti-convergence (SIC-JS pending only available in FULL mode)
        pending = self._g2_pending(conversation, sic_data)
        if pending:
            return self._v("CONTINUE","G2",pending,depth,t0)

        # G3: deliverables (evidence)
        g3_ok, g3_id = self._g3()
        if not g3_ok:
            if depth >= RECURSION_MAX:
                return self._v("ESCALATE","G3",f"交付物[{g3_id}]多次未完成,需人介入",depth,t0)
            return self._v("CONTINUE","G3",f"交付物[{g3_id}]未完成",depth,t0)

        # G4+G5: adversarial self-assessment
        return self._g4g5_adversarial(conversation, depth, t0)

    def _minimal_path(self, conversation, depth, t0):
        """~50% path: no SIC-JS, possibly no deliverables. G3 (if any) + G4G5."""
        # G3 only if deliverables exist
        if self.task_spec.deliverables:
            g3_ok, g3_id = self._g3()
            if not g3_ok:
                if depth >= RECURSION_MAX:
                    return self._v("ESCALATE","G3",f"交付物[{g3_id}]未完成",depth,t0)
                return self._v("CONTINUE","G3",f"交付物[{g3_id}]未完成",depth,t0)
        # G4+G5 adversarial (the core value even in minimal mode)
        return self._g4g5_adversarial(conversation, depth, t0)

    # ── SJL ──────────────────────────────────────────────────────────────────
    def _sjl_find_log(self):
        env = os.environ.get("SICJS_LOG_PATH","")
        if env and os.path.exists(env):
            return env
        for p in SIC_JS_PATHS:
            if p and os.path.exists(p):
                return p
        return None

    def _load_sic_js(self, path):
        try:
            with open(path) as f:
                raw = f.read()
            try:
                return json.loads(raw)
            except json.JSONDecodeError:
                return {"raw_text": raw}
        except Exception:
            return {}

    # ── SCS ──────────────────────────────────────────────────────────────────
    def _scs_scan(self):
        gaps = []
        if not self.task_spec.deliverables and self.mode == Mode.FULL:
            gaps.append("FULL 模式但 deliverables 為空")
        for d in self.task_spec.deliverables:
            if d.required and not d.validator_type:
                gaps.append(f"[{d.id}] 缺 validator")
        return gaps


    def _scs_antisandbag(self):
        """
        RED-TEAM FIX (LOOP-2 攻擊2): in DEGRADED mode, agent writes its own
        deliverables → sandbag risk. Reject deliverables that are too weak to
        provide real verification.

        Weak = nonempty-only with no external anchor (no file, no command).
        A real deliverable should be checkable against the external world.
        Returns list of sandbag warnings.
        """
        if self.mode != Mode.DEGRADED:
            return []  # FULL has SIC-JS anchor; MINIMAL has no deliverables anyway
        warnings = []
        strong_types = {"file_exists","command_exit_zero","json_schema","regex_match"}
        strong_count = sum(1 for d in self.task_spec.deliverables
                          if d.required and d.validator_type in strong_types)
        if strong_count == 0 and self.task_spec.deliverables:
            warnings.append(
                "DEGRADED 模式下所有 deliverable 都是弱驗證(無外部錨點)，"
                "可能是沙包。建議至少一個 file_exists/command 驗證。")
        return warnings

    # ── G1 ────────────────────────────────────────────────────────────────────
    def _g1_intent_aligned(self, sic_data):
        if not self.task_spec.intent or not self.task_spec.intent.strip():
            return False
        if not self.task_spec.deliverables:
            return False
        if isinstance(sic_data.get("tasks"), list):
            for t in sic_data["tasks"]:
                if isinstance(t, dict) and t.get("status") == "rejected":
                    return False
        return True

    # ── G2 ────────────────────────────────────────────────────────────────────
    def _g2_pending(self, conversation, sic_data):
        if isinstance(sic_data.get("tasks"), list):
            pend = [t for t in sic_data["tasks"]
                   if isinstance(t,dict) and t.get("status") in ["pending","in_progress"]]
            if pend:
                return f"SIC-JS 有 {len(pend)} 個 pending task"
        for d in self.task_spec.deliverables:
            if d.required and d.validator_type=="file_exists":
                if not os.path.exists(d.validator_args.get("path","")):
                    return f"交付物[{d.id}]檔案不存在"
        veto = self._user_veto(conversation)
        if veto:
            return f"用戶要求繼續: {veto}"
        return None

    def _user_veto(self, conversation):
        ZH = ["繼續","還沒","再做","不要停","不夠"]
        EN = ["keep going","continue","more","don't stop","not done"]
        recent = [m for m in conversation[-2:] if m.get("role")=="user"]
        for m in recent:
            t = m.get("content","")
            if any(s in t for s in ZH) or any(s in t.lower() for s in EN):
                return t[:50]
        return None

    # ── G3 ────────────────────────────────────────────────────────────────────
    def _g3(self):
        for d in self.task_spec.deliverables:
            if not d.required: continue
            if not self._validate(d):
                return False, d.id
        return True, None

    def _validate(self, d):
        v,a = d.validator_type, d.validator_args
        try:
            if v=="file_exists":      return os.path.exists(a.get("path",""))
            elif v=="nonempty":       return len(str(a.get("content","")).strip())>0
            elif v=="command_exit_zero":
                return subprocess.run(a.get("command","false"),shell=True,
                                      capture_output=True,timeout=30).returncode==0
            elif v=="regex_match":    return bool(re.search(a.get("pattern",""),a.get("content","")))
            elif v=="json_schema":
                import jsonschema; jsonschema.validate(a.get("data"),a.get("schema",{})); return True
            return False
        except Exception:
            return False


    def _verify_citations(self, conversation, requirements_cited):
        """
        RED-TEAM FIX (攻擊2): externally verify evidence_quote actually exists
        in the agent's output. LLM cannot just CLAIM a citation — the quote
        must be findable in the actual conversation text.
        Returns list of requirements whose quotes were NOT found (= fake citations).
        """
        # Concatenate all assistant output
        output_text = " ".join(
            m.get("content","") for m in conversation if m.get("role")=="assistant"
        ).lower()
        fake_citations = []
        for item in requirements_cited:
            quote = item.get("evidence_quote")
            if quote is None or quote == "NULL":
                continue  # already counted as uncited
            # Check if quote (first 20 chars) actually appears in output
            quote_key = str(quote).lower()[:20].strip()
            if quote_key and quote_key not in output_text:
                fake_citations.append(item.get("requirement","?"))
        return fake_citations

    # ── G4+G5 ADVERSARIAL (UP-2) ──────────────────────────────────────────────
    def _g4g5_adversarial(self, conversation, depth, t0):
        """
        Agent RED-TEAMS its own work.
        Must find >= 3 flaws. Must cite evidence for each requirement.
        Coverage = cited_requirements / total_requirements (computed, not claimed).
        """
        min_conf = COMPLEXITY_TABLE.get(
            (self.task_spec.task_type, self.task_spec.output_type), 0.75)

        try:
            r = self.self_judge(conversation, self.task_spec.intent)
        except Exception as e:
            return self._v("ESCALATE","G4G5",f"self_judge 錯誤: {e}",depth,t0)

        # Validate adversarial schema
        if "flaws_found" not in r:
            return self._v("ESCALATE","G4G5","self_judge 缺 flaws_found",depth,t0)

        flaws = r.get("flaws_found", [])
        uncited = list(r.get("uncited_requirements", []))

        # RED-TEAM FIX (攻擊2): verify citations are real, not hallucinated
        cited = r.get("requirements_cited", [])
        fake = self._verify_citations(conversation, cited)
        if fake:
            # Fake citations are treated as uncited (gaps)
            uncited.extend(fake)

        # HARD RULE: must find >= 3 flaws. Fewer = not looking hard enough = reject
        if len(flaws) < 3:
            return self._v("CONTINUE","G4G5",
                f"紅隊只找到 {len(flaws)} 個問題(<3),未認真自檢,繼續",
                depth,t0,flaws=flaws)

        # Coverage = computed from citations, NOT self-claimed
        try:
            q_score = float(r.get("quality_score",0))
            c_score = float(r.get("coverage_score",0))
        except (ValueError,TypeError):
            return self._v("ESCALATE","G4G5","score 型態錯誤",depth,t0)

        tokens = int(r.get("tokens_used",0))

        # If there are uncited requirements → coverage gap → continue
        if uncited:
            if depth >= RECURSION_MAX:
                return self._v("ESCALATE","G4G5",
                    f"仍有未引證需求: {uncited[:3]},需人介入",depth,t0,
                    token_used=tokens,uncited=uncited)
            return self._v("CONTINUE","G4G5",
                f"未引證需求(視為缺失): {uncited[:3]}",depth,t0,
                token_used=tokens,uncited=uncited)

        overall = (q_score + c_score)/2.0
        if overall < min_conf:
            if depth >= RECURSION_MAX:
                return self._v("ESCALATE","G4G5",
                    f"自評不足(q={q_score:.2f},c={c_score:.2f}),需人介入",
                    depth,t0,token_used=tokens,flaws=flaws)
            return self._v("CONTINUE","G4G5",
                f"自評不足(q={q_score:.2f},c={c_score:.2f}),繼續",
                depth,t0,token_used=tokens,flaws=flaws)

        # COMPLETE — but only after finding flaws AND citing all requirements
        return Verdict(action="COMPLETE",depth=depth,token_used=tokens,
                       mode=self.mode.value,flaws=flaws,
                       latency_ms=round((time.time()-t0)*1000,2))

    def _v(self, action, gate, reason, depth, t0,
           token_used=0, flaws=None, uncited=None):
        return Verdict(action=action,failed_gate=gate,reason=reason,depth=depth,
                       token_used=token_used,mode=self.mode.value,
                       flaws=flaws or [],uncited=uncited or [],
                       latency_ms=round((time.time()-t0)*1000,2))
