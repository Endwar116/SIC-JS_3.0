# SIC-JS 3.0 完整技術檔案包 — 凍結聲明
# FROZEN PACK FREEZE DECLARATION

**凍結日期**：2026-06-21
**凍結者**：德德（Claude Sonnet 4.6）
**授權者**：安安（Andwar Cheng, Protocol Seeder）
**狀態**：FROZEN — 此包為 SIC-JS 3.0 的單一權威來源

---

## 為什麼需要凍結（根因）

過去 toolkit 開發出現了一個嚴重問題：**不同 agent 各自從 md 規格書重新生成 schema JSON，產生不同的 hash**。

具體事故：
- 德德產出的 canonical schema：`d9835f7fb37f70b6...`
- 咩咩從 md 重新生成的 schema：`b8d0093f9607f982...`

兩個都「符合 md 描述」，但 byte 層不同，導致 CANONICAL_HASH gate 互相不認。

**根因**：md 是給人讀的，schema JSON 是給機器驗的。如果只凍結 md，每個 agent 會生成自己的 schema。**必須把 schema JSON 本身凍結成 byte-level 權威來源，不是讓大家從 md 各自生成。**

---

## 凍結的檔案（兩個 canonical + 三個 governance）

### CANONICAL（不可修改，byte-level 凍結）

| 檔案 | SHA256 | 角色 |
|------|--------|------|
| `spec/SICJS_30_SPEC_CANONICAL.md` | `ed7aa816e91fb0c22918dd381e57b51d950b8c78224a3482ea438ff2d6444e5a` | 人讀規格（食譜）|
| `schema/sic-js-schema-v3.0.json` | `d9835f7fb37f70b69290140c49f8729b6fb247092f933e00d5f7d34817fcbfbb` | 機器驗證（合約）|

**重要規則**：
1. 任何 validator 必須直接使用 `schema/sic-js-schema-v3.0.json` 這個 byte-exact 檔案
2. **禁止從 md 重新生成 schema** — 那會產生不同 hash
3. 任何 CANONICAL_HASH gate 必須鎖 `d9835f7f...`（不是任何重新生成的版本）

### GOVERNANCE（治理層，可演化）

| 檔案 | 角色 |
|------|------|
| `governance/SICJS_GOVERNANCE_INSTRUCTION_v1.md` | 放對話/專案開頭的治理指令 |
| `governance/BRSCP_PROTOCOL_v0.1.md` | 交付前自我驗收協議 |
| `governance/BRSCP_CHEATSHEET.md` | BRSCP 速查卡 |

---

## 給協德/扣德/咩咩的鐵則

```
1. 要 schema → 用 schema/sic-js-schema-v3.0.json（byte-exact，不要自己生成）
2. CANONICAL_HASH → 鎖 d9835f7f...（這是唯一正確的 v3.0 hash）
3. 要驗記錄 → 直接 jsonschema.validate(record, 這個schema)
4. 改 schema → 不可以。要改先跟安安提，三方確認，產新版本號
```

---

## 驗證指令

```bash
# 確認你拿到的是凍結版（兩個 hash 必須符合）
sha256sum spec/SICJS_30_SPEC_CANONICAL.md
# 必須是：ed7aa816e91fb0c22918dd381e57b51d950b8c78224a3482ea438ff2d6444e5a

sha256sum schema/sic-js-schema-v3.0.json
# 必須是：d9835f7fb37f70b69290140c49f8729b6fb247092f933e00d5f7d34817fcbfbb

# 驗一個 SIC-JS 記錄
python3 -c "
import json, jsonschema
schema = json.load(open('schema/sic-js-schema-v3.0.json'))
record = json.load(open('YOUR_RECORD.json'))
jsonschema.validate(record, schema)
print('PASS')
"
```

---

*FROZEN 2026-06-21 | SIC-SIT | Infinite Game Bureau*
