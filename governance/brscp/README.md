# BRSCP v0.1 技術包
# AI 交付前自我驗收協議 — 即用版

**版本**：v0.1（可用版，不依賴 pipeline）
**日期**：2026-06-21
**代號**：BRSCP（協議全名）/ SCS（SIC-SIT 內部代號）

---

## 30 秒理解

BRSCP 讓 AI 在說「完成了」之前先自我驗收。
核心：**別信「感覺做完了」，要證據。**

兩個最重要的檢查：
- **G3**：宣稱完成的東西，要有外部證據（檔案真的在、程式真的跑）
- **G4G5**：強迫自己找出 3 個工作上的問題（找不到 = 沒認真找）

---

## 這個包有什麼

| 檔案 | 用途 | 給誰 |
|------|------|------|
| `BRSCP_PROTOCOL_v0.1.md` | ★核心協議（純文字，對話框可貼） | LLM / 對話框 / 專案檔案 |
| `CHEATSHEET.md` | 一頁速查卡 | 隨時參考 |
| `USAGE_EXAMPLES.md` | 使用範例（對話框 + 程式） | 學怎麼用 |
| `brscp_v04.py` | 可執行 Python 版 | agent 程式化使用 |
| `README.md` | 本文件 | 索引 |

---

## 三種用法

### 用法 1：對話框 / Claude（最簡單）
把 `BRSCP_PROTOCOL_v0.1.md` 貼進對話，或放進專案知識庫。
LLM 讀完後，在交付前自我執行這套協議。
不需要任何程式環境。

### 用法 2：放專案檔案
把 `BRSCP_PROTOCOL_v0.1.md` 放進專案。
加一句 project instruction：
> 完成任務前參考 BRSCP_PROTOCOL_v0.1.md 自我驗收，特別是 G3 和 G4G5。

### 用法 3：agent 程式化
```python
from brscp_v04 import BRSCPVerifier, TaskSpec, Deliverable
# 見 USAGE_EXAMPLES.md 範例 B
```

---

## 從哪開始讀

1. 先讀 `CHEATSHEET.md`（一頁，30 秒）
2. 要用就讀 `BRSCP_PROTOCOL_v0.1.md`（完整協議）
3. 要看例子讀 `USAGE_EXAMPLES.md`
4. 要寫程式讀 `brscp_v04.py`

---

## 三模式（記住「有清單就有 95%」）

```
FULL     有 SIC-JS 記錄        100%
DEGRADED 沒記錄但有清單         95%  ← 任務開頭講清楚要做什麼就到這
MINIMAL  什麼都沒有             20%  ← 避免
```

---

## 誠實的限制

- G4G5 的 judge 還是 agent 自己（FM-3.3 未完全解決，只緩解）
- 效果數字（100/95/20%）是結構估算，不是實測
- 這是 v0.1，可用但不完美。完整工程版在開發中。

---

## 一句話

**有清單就有 95%。開頭花 30 秒講清楚要做什麼，交付前確認證據、找自己 3 個問題。**

---

*BRSCP v0.1 | SIC-SIT | 2026-06-21*
