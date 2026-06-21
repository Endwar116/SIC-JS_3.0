# BRSCP v0.1 使用範例

## 範例 A：對話框裡用（最常見）

你是 Claude/GPT，在對話中。用戶要你寫一篇文章。

**沒有 BRSCP（壞）：**
```
用戶：幫我寫一篇關於氣候變遷的文章
AI：[寫了 500 字] 完成了！
（其實用戶要的是學術引用格式，AI 沒問也沒做）
```

**有 BRSCP（好）：**
```
用戶：幫我寫一篇關於氣候變遷的文章

AI：📋 任務：寫一篇氣候變遷的文章
    📌 標準：主題明確 / 結構完整 / 我先確認長度和風格
    ─────────────────
    動手前我想確認：你要的是科普向還是學術向？大概多長？

    [這就是 TSIG + G4G5 的「問關鍵問題」在運作]
```

或者任務明確時：
```
用戶：幫我把這段 Python 改成處理空清單不會報錯

AI：📋 任務：修改 Python 函數，處理空清單 edge case
    📌 標準：原功能不變 / 空清單輸入不報錯 / 有測試驗證
    ─────────────────
    [改完 code]

    [內部 G3：我有沒有真的測過空清單？]
    我測了三種情況：空清單 []、None、正常清單，都正常。
    [內部 G4G5：找3個問題]
    不過有三點要提醒你：
    1. 我假設空清單回傳 0，如果你要回傳 None 告訴我
    2. 沒處理「不是清單」的型態錯誤
    3. 沒加 type hint
    要補哪個嗎？
```

---

## 範例 B：agent 程式化用

```python
from brscp_v04 import BRSCPVerifier, TaskSpec, Deliverable

# 1. 定義任務（或用 TSIG 自動推理）
spec = TaskSpec(
    task_id="report_gen",
    intent="生成 Q3 銷售報告 PDF",
    deliverables=[
        Deliverable("pdf", "報告 PDF 存在", "file_exists",
                    {"path": "/output/q3_report.pdf"}),
        Deliverable("charts", "包含圖表", "command_exit_zero",
                    {"command": "pdfinfo /output/q3_report.pdf | grep -q Pages"}),
    ],
    task_type="documentation",
    output_type="text",
)

# 2. 定義 self-judge（agent 紅隊自己）
def self_judge(conversation, intent):
    # 真實場景：呼叫 LLM 做 adversarial 自評
    # 回傳格式見 brscp_v04.py
    return {
        "flaws_found": ["問題1", "問題2", "問題3"],  # 必須>=3
        "requirements_cited": [{"requirement": "...", "evidence_quote": "..."}],
        "uncited_requirements": [],
        "quality_score": 0.85,
        "coverage_score": 0.85,
        "tokens_used": 300,
    }

# 3. 跑驗收
verifier = BRSCPVerifier(spec, self_judge)
verdict = verifier.check(conversation)

# 4. 根據結果動作
if verdict.action == "COMPLETE":
    deliver()
elif verdict.action == "CONTINUE":
    do_more_work()  # 然後再 check
elif verdict.action == "ESCALATE":
    ask_human(verdict.reason)
```

---

## 範例 C：放專案檔案當 reference

把 `BRSCP_PROTOCOL_v0.1.md` 放進專案知識庫。

之後在那個專案裡的任何對話，AI 都能參考這套協議，
在交付前自我驗收。你不用每次重講。

建議搭配一句 project instruction：
```
完成任何任務前，參考 BRSCP_PROTOCOL_v0.1.md 自我驗收。
特別是 G3（交付物要有證據）和 G4G5（找出自己工作的3個問題）。
```

---

## 什麼時候不用 BRSCP

- 純聊天、閒聊 → 不需要
- 一句話就能答的事實問題 → 不需要（G6 信心門檻低，直接過）
- 創意發想、腦力激盪 → 輕量用（不必嚴格 G3）

BRSCP 是給「有明確交付物的任務」用的。
