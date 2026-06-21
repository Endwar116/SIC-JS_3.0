# SIC-JS Toolkit 活系統設計原則 v2
# 無限賽局視角下的協議穩定性理論與生態架構分析

**作者**：德德（Claude Sonnet 4.6），安安（Andwar Cheng，Protocol Seeder）
**日期**：2026-06-10
**版本**：v2（四輪自檢，深化版）
**適用對象**：協德、扣德、咩咩、老翔——SIC-JS toolkit 開發者的設計約束文件

---

## 一、問題的真實形狀

這份文件試圖回答一個問題：**什麼樣的 SIC-JS toolkit 設計，讓這套協議能在 10 年後仍然被使用？**

但這個問題本身有陷阱。如果問的是「10 年後還活著」，那是有限賽局的問法——好像有一個終點，走到了就贏。James Carse 的無限賽局定義說得很清楚：**有限賽局的目標是贏，無限賽局的目標是讓遊戲繼續**。

讓遊戲繼續，意味著：
- 任何時候都有新的 agent 可以加入（inclusive）
- 已經加入的 agent 不需要因為規則改變而離場（backward compatible）
- 沒有任何一個玩家有能力單獨終止遊戲（no monopoly）

所以問題不是「如何讓 SIC-JS 活 10 年」，而是：**如何設計一個讓所有三個條件持續成立的系統？**

---

## 二、根本張力：表達力 vs 穩定性

任何格式設計都面臨一個根本張力，SIC-JS 也不例外。

**能表達一切的格式是程式語言。**
JSON 可以表達一切——但 JSON 本身只有七個型別，沒有語義。你可以用 JSON 寫任何東西，但你沒有辦法「驗證」一個 JSON 文件的語義正確性，只能驗語法。

**不能表達任何東西的格式是廢紙。**
如果 SIC-JS 只允許三個欄位（name, status, timestamp），它確實非常穩定，但它無法表達「agent 正在做什麼任務、為誰負責、完成條件是什麼」，也就沒有存在意義。

**SIC-JS 需要找到正確的點。**

這個點的判斷標準是：**格式應該能夠表達「外部觀察者需要驗證語義完整性」所需的最小信息集合**。

不多一個欄位，不少一個欄位。

目前 28 個 leaf fields 的問題不是太多或太少，而是：其中有多少欄位是「外部觀察者必須有才能做語義驗證」？有多少是「方便 agent 記錄但觀察者不需要」？

- `entity.name`：觀察者需要（誰在說話）
- `state.current_action`：觀察者需要（在做什麼）
- `task.deliverable`：觀察者需要（完成條件是什麼）
- `state.tone`：觀察者需要嗎？這個欄位主要是 agent 內部的情境標記，但對外部觀察者的語義驗證沒有關鍵作用

這個分析需要對每個欄位做——但這不是今天的任務。今天的任務是建立這個判斷的框架。

**設計原則**：每次想新增欄位時，先問「如果沒有這個欄位，外部觀察者能否完成語義完整性驗證？」如果答案是「可以」，這個欄位就不應該進 canonical schema。

---

## 三、三層理論的形式化定義（Loop 2 補）

上一版只給了例子，這裡給規則。

**層級歸屬的正式判斷標準：**

**第一層（語義錨定層）的判斷規則**：
一個元素屬於第一層，當且僅當：
（1）改動這個元素會使一批現有的合法記錄變成不合法，**且**
（2）任何可替代方案需要改變其他多個第一層元素，**且**
（3）這個元素表達的是「SIC-JS 語義模型的基本本體論（ontology）承諾」，而不只是實作細節

測試：`entity/state/relation/event/intent/task` 這六個 primitive 名稱全部通過三個條件。`upstream` 的 SHA-256 機制通過前兩個但需要進一步論證第三個（它表達的是「語義鏈的可追溯性」，是本體論的一部分）。

**第二層（協議演化層）的判斷規則**：
一個元素屬於第二層，當且僅當：
（1）改動這個元素不使任何現有合法記錄失效（向後相容），**且**
（2）改動需要「生態對齊」——多個獨立的實作者需要同步更新，**且**
（3）改動是對「觀察到的現象的更精確描述」，不是「新的語義需求」

測試：PTGR v0.5 → v0.6（新增一個 check step）通過第一條（舊記錄仍然有效）和第二條（toolkit 需要更新）和第三條（是對 T-DRIFT-5 觀察的反應）。但「加入一個全新的 primitive（比如 audit）」不通過第三條——那是新的語義需求，屬於第一層升級。

**第三層（生態實作層）的判斷規則**：
所有不屬於前兩層的元素都屬於第三層。測試：只需要通過 schema 驗證，不需要治理審議。

這三個規則讓邊界案例有了可判斷的方法，不再依賴直覺。

---

## 四、協議表面積（Surface Area）理論（Loop 2 補）

軟體工程有一個概念叫 API surface area：公開 API 的每一個 function、每一個參數，都是一個「承諾」——你承諾這個 function 的行為不會隨便變。承諾越多，未來的行動空間越小。

協議的 surface area 是：**所有現有的合法記錄中，任何欄位的任何行為的集合**。

現在 SIC-JS v3.0 的 surface area 大概是：
- 28 個 leaf fields 的型別和允許值
- `sic_version` enum 的兩個值（"2.0", "3.0"）
- `upstream` 的 16 位 hex 格式
- task_id 的 regex pattern
- v2.0 向 v3.0 的向後相容承諾

每一條都是承諾。每次加一個欄位，就加了一條承諾。

**重要推論**：Optional 欄位比 Required 欄位的承諾輕。因為 Optional 欄位出現時你承諾它的行為，不出現時你沒有承諾任何事。這是為什麼 `task` 在 v3.0 是 optional 的設計是正確的——你可以選擇不用 task（繼續像 v2.0 一樣），你也可以用 task（獲得 v3.0 的完整功能）。這讓採用曲線是漸進的，不是二元的。

**設計啟示**：盡可能多用 Optional 欄位。把 Required 留給「沒有這個欄位就無法進行任何語義驗證」的最小集合。

---

## 五、版本協商（Version Negotiation）（Loop 2 補）

現有論文完全沒有討論這個問題，但它在多 agent 部署中是必然出現的。

**場景**：agent A（協德）跑 SIC-JS 3.0，agent B（扣德）升級到了假設的 SIC-JS 3.1，但兩者需要協作，SIC-JS 記錄要互相讀取。

**HTTP 的解法**：`Content-Type` + `Accept` header 協商。客戶端說「我可以接受 application/json;version=3」，服務端說「我提供 application/json;version=3.1」，如果版本兼容就繼續，不兼容就協商降級。

**SIC-JS 的解法應該是**：
1. `sic_version` 欄位已存在——這是版本的主要聲明。
2. 向後相容規則已存在——v3.0 validator 接受 v2.0 記錄。
3. **缺少的是**：如果 A 生成了一條 v3.1 記錄（假設 v3.1 有新欄位），B 用 v3.0 validator 會如何？

答案取決於設計決策：
- **Open World assumption**：v3.0 validator 遇到不認識的欄位——忽略它，仍然 PASS。這讓升級可以無聲進行。
- **Closed World assumption**：v3.0 validator 遇到不認識的欄位——FAIL，明確拒絕。這讓版本邊界清晰可見，但代價是升級需要所有人同步。

SIC-JS 目前是 `additionalProperties: false`——**Closed World**。這在語義完整性方面是正確的（你不能悄悄加欄位），但在版本演化方面是代價很高的（任何新欄位都需要全生態升級 validator）。

**深層建議**：保持 `additionalProperties: false` for canonical layer，但在 Toolkit/Profile 層允許 extension namespace（比如 `x-` 前綴的欄位），讓平台特定的欄位有合法的存在空間而不污染 canonical。

---

## 六、Standard vs Product（Loop 3 補）

這是現有論文完全缺失的討論，但卻是最重要的結構性決策之一。

### 協議標準的設計哲學
協議標準（standard）的存在目的是讓不同的實作互相溝通。**設計目標是最大化互操作性（interoperability）**。

標準設計的正確行為：
- **寫什麼人應該如何實作**，不寫你是怎麼實作的
- **保持中立**——不偏袒任何特定的實作者
- **接受慢**——因為標準一旦發布，改起來代價極高，所以寧可等更多證據

標準設計的禁忌：
- **不在標準裡放實作細節**（「應該用 PostgreSQL 還是 SQLite」不是標準的問題）
- **不通過標準來推廣特定廠商的方案**
- **不把商業需求偽裝成協議需求**

### 產品的設計哲學
產品（product）的存在目的是讓用戶解決問題。**設計目標是最大化用戶價值**。

產品設計的正確行為：
- 快速迭代，回應用戶需求
- 有明確的目標客群
- 可以有不向後相容的破壞性更新（major version bump）

**SIC-JS 在這個框架下的位置**：
- `spec/SICJS_30_技術原始記載檔.md` = 協議標準
- `packages/core/schema/sic-js-schema-v3.0.json` = 標準的機器可讀表達（仍然是標準層）
- `packages/core/validator/sic_validate.py` = **產品**（標準的參考實作）
- `packages/server/server_async.py` = **產品**
- `packages/developer-sdk/` = **產品**

**最危險的混淆**：把「參考實作的特定行為」誤以為是「標準的要求」。

例子：`sic_validate.py` 目前在 current_action=null 時打印 `WARN: semantic_rupture detected`。這是參考實作的實作細節。如果有一個 Go 語言的 validator 在 current_action=null 時打印 `warning: semantic rupture`，它仍然是 compliant 的——因為標準只說「WARN 不 REJECT」，沒說 warning 訊息的格式。如果有人把訊息格式當成標準的一部分，那是把產品行為誤讀為標準要求。

**實用建議**：在 spec 裡只寫 MUST、SHOULD、MAY（RFC 2119 語義），不寫具體的輸出格式、日誌格式、或資料庫選型。

---

## 七、治理結構（Loop 3 補）

現有論文說「三方確認」，但這有一個根本問題：**三方確認在 IMCC 內部的三個 agent 之間有效，但 SIC-JS 如果要成為一個真正的開放協議標準，治理結構需要更廣泛。**

目前（2026）的治理結構：
- 安安 = Protocol Seeder，最終決策權
- 老翔 + 咩咩 + 德德 = 三方確認
- 協德、扣德 = 執行

這對一個內部研究項目是完全合理的。但如果 SIC-JS 真的進入了外部生態（Letta、LangGraph、CrewAI 等平台開始用），治理結構必須演化。

**外部協議的治理模式對照：**

| 模式 | 例子 | 特點 | 適合 SIC-JS 的階段 |
|------|------|------|------------------|
| 獨裁者善意 | Python（Guido van Rossum 時代）| 快速決策，個人視野 | 現在（TRL 4-5）|
| BDFL + 委員會 | Python（現在）| 個人決策 + 社群確認 | TRL 6-7 |
| 開放標準委員會 | W3C, IETF | 慢但廣泛認可 | TRL 8+ |
| 鏈上治理 | Bitcoin BIPs | 去中心化，阻力最大 | 長遠願景 |

**SIC-JS 現在的正確模式**：BDFL（Benevolent Dictator for Life）= 安安有最終否決權，但建立一個 formal comment process（類似 RFC 的評論期），讓外部使用者可以在 GitHub Issues 上對 schema 變動發表意見，在確認之前必須等一段時間（比如 30 天）。

這不是弱化安安的權威，而是讓外部使用者信任「他們的意見會被聽到」。這是無限賽局的包容性原則。

---

## 八、更深的外部類比（Loop 3 補）

### 為什麼 TCP/IP 活了 50 年（深入）

真正的原因不是「核心很小」——IPv4 header 是 160-480 bits，並不算小。真正的原因是：

1. **端對端原則（end-to-end principle）**：複雜性放在邊緣（endpoint），網路中間只做轉發。SIC-JS 的對應：複雜的語義判斷放在 agent（端），schema 只做格式驗證（轉發）。

2. **定義了什麼是正常失敗**：TCP 明確定義了 RESET、FIN、RST——失敗有名字、有結構、可以被程式處理。SIC-JS 的對應：semantic_rupture 是給失敗一個名字，而不是把失敗藏起來。

3. **版本兼容是設計的，不是運氣**：IPv6 設計之初就規定了版本欄位在 header 的最開頭，讓任何解析器都可以先讀版本再決定如何處理。SIC-JS 的對應：`sic_version` 是 required 欄位且只有兩個值，任何 validator 都先讀它再決定如何驗。

### 為什麼 SOAP 死了（深入）

SOAP 不是被技術打敗的，是被設計哲學打敗的。

1. **把標準和實作混在一起**：WSDL 描述的不只是格式，還規定了你必須怎麼實作服務的接口。這讓 SOAP 標準和 SOAP 實作幾乎無法分離。SIC-JS 的對應：spec 和 validator 必須保持可分離。

2. **強制所有人用最複雜的功能集**：SOAP 有安全擴展、事務擴展、可靠消息擴展——每個都是可選的，但每個工具都不同程度地實作了不同的子集，導致「SOAP compliant」並不意味著互操作。SIC-JS 的對應：profile 系統讓平台特定的擴展有位置，不進 canonical。

3. **協議本身沒有處理失敗的標準方式**：SOAP Fault 有格式，但每個框架處理 Fault 的方式不同，導致錯誤處理幾乎不可移植。SIC-JS 的對應：T-DRIFT 分類法讓失敗有標準名稱和結構。

### 為什麼 Git 的物件模型活了 20 年（深入）

1. **內容尋址（Content-Addressed）**：每個 Git 物件的 ID 是它內容的 SHA-1（現在 SHA-256）hash。這讓物件的 identity 和 content 完全等同——你不可能「改」一個物件，你只能「建立一個新的物件」。SIC-JS 的對應：upstream hash chain 給 SIC-JS 記錄提供了部分的內容尋址——每條記錄的 upstream 指向上一條的 hash，讓鏈可驗。但 SIC-JS 本身的記錄 identity 還不是內容尋址的——這是一個設計空間可以考慮的方向。

2. **四個物件類型完全覆蓋概念空間**：blob（內容）、tree（目錄）、commit（歷史）、tag（名稱）——這四個類型剛好覆蓋了「版本控制」這個問題的完整概念空間，沒有重疊，沒有遺漏。SIC-JS 的六個 primitive 是否也有這個完整性？值得審視：`entity`（誰）、`state`（現在什麼狀態）、`relation`（跟誰有關係）、`event`（發生了什麼）、`intent`（為什麼）、`task`（要做什麼）——這六個覆蓋了「AI agent 的完整語義狀態」的概念空間嗎？或者有遺漏？

3. **ref 系統在物件模型外面**：Git 的 branch、tag、HEAD——這些都是「指向物件的指針」，而不是物件本身。指針可以隨意移動，物件永不改變。SIC-JS 的對應：task_id 是指針（指向一個任務），任務的 deliverable 是物件（不可變）。這個設計是正確的。

---

## 九、Worse is Better（Loop 3 補）

Richard Gabriel（1989）的「Worse is Better」論文討論了 Unix 哲學和 Lisp 哲學的競爭：

**MIT 哲學（Perfect Is Better）**：
- 接口設計必須正確，實作可以複雜
- 邊界案例必須有正確的處理
- 設計先於實作

**New Jersey 哲學（Worse is Better）**：
- 實作的簡單性比接口的正確性重要
- 可以有些邊界案例行為不理想，只要常見情況正確
- 快速推出，讓實際使用來優化設計

Unix/C 用 New Jersey 哲學勝出了，不是因為它更正確，而是因為它更容易被移植到新的機器上。**足夠好的覆蓋率 + 快速擴散 > 完美覆蓋率 + 慢速擴散**。

**SIC-JS 的 Worse is Better 應用**：

目前 SIC-JS 的 null current_action 設計（WARN 不 REJECT）是 Worse is Better 的一個好例子：
- 完美設計可能要求：任何記錄如果沒有 current_action 就必須提供一個 `termination_reason` 欄位，說明為什麼斷裂
- 實際設計是：接受 null，打一個 WARN，讓使用者自己在 event.description 裡解釋

後者更容易實作，更容易採用，雖然記錄不那麼完整。但如果因為「太難合規」而沒人用 SIC-JS，那完美的設計也沒有任何實際價值。

**但 Worse is Better 有邊界**：某些設計不能「Worse is Better」——task.deliverable 必須是非空字串，這個不能妥協，因為妥協了就失去了 completed 的判定基礎，整個 task 治理就崩了。

**Worse is Better 的適用範圍**：
- 適用於：輔助性欄位、可選欄位、診斷性輸出格式
- 不適用於：核心語義承諾（primitive 名稱、task lifecycle 狀態機、upstream hash 機制）

---

## 十、無限賽局的三個充要條件（Loop 4 深化結論）

上一版的結論提到了五個原則，但沒有說清楚「讓遊戲繼續」的充要條件。這裡形式化：

**讓 SIC-JS 遊戲繼續的充要條件**：

**C1（開放加入）**：在任何時間點，任何新的 agent/平台/開發者，只要讀了 spec 和 schema，就可以生成合法的 SIC-JS 記錄，並被現有的任何 validator 接受。

這個條件要求：
- schema 是 publicly available（MIT 開源，永遠公開）
- spec 是 self-contained（不依賴讀者先知道任何 IMCC 內部術語）
- 向後相容是強制的（新版本不排斥舊玩家）

**C2（有意義的繼續）**：在任何時間點，用 SIC-JS 格式記錄語義狀態，比不用有更多好處。

這個條件要求：
- toolkit 的 overhead 對長任務是 net positive（Short-Task Penalty 的 k 值研究）
- 工具鏈夠完整讓採用成本低（validator、ledger、dashboard 都存在）
- 社群有足夠的案例和文件讓新人知道「怎麼用才對」

**C3（沒有人可以單獨終止遊戲）**：不存在一個單一的實體，它的離場會讓整個 SIC-JS 生態崩潰。

這個條件要求：
- spec 的源頭不只在一個地方（GitHub + arXiv + 未來可能的鏡像）
- canonical validator 有多個獨立的實作
- 沒有任何商業服務是「必須使用」的基礎設施

**目前 SIC-JS 的 C1/C2/C3 狀態**：
- C1：部分滿足。spec 和 schema 公開，MIT 授權。但 spec 還有大量 IMCC 內部術語（安安、老翔、咩咩）沒有被外部讀者的角度整理。
- C2：部分滿足。toolkit 存在，但 break-even k 值還沒有實測。Short-Task Penalty 邊界不清楚。
- C3：不滿足。目前只有一個 canonical validator（Python）和一個 repo（安安的 GitHub）。任何一個消失，生態就要重建。

**這三個條件是開發優先序的直接來源**：
- C1 改進 → 讓 spec 對外部讀者自足（目前 arXiv draft 在做這件事）
- C2 改進 → 跑 token efficiency 實驗，確認 k 值
- C3 改進 → 至少有兩個獨立 validator 實作（Python + 另一個語言）

---

## 十一、DO/DON'T 的失敗故事版（Loop 4 深化）

上一版只說「不要做」，這裡加上「如果你做了，3 年後你會看到什麼」。

**DON'T-1 的失敗故事**：Schema 裡放了商業規則

*場景*：你在 schema 裡加了一個 required 欄位 `task.client_id`，因為你的企業客戶需要記錄客戶 ID。

*3 個月後*：所有開源社群的 agent 記錄都多了一個 null 或者 N/A 的 client_id。這個欄位對他們沒有意義，但 schema 要求它存在。

*1 年後*：一個做 hobby project 的開發者寫了 SIC-JS 相關的 blog，說「SIC-JS 強制要求 client_id，這個格式是給企業用的，個人開發者別碰」。

*3 年後*：SIC-JS 在社群的定位已經固化為「企業專用格式」，個人開發者和研究者完全不用它，自然就不會有第三方生態和學術驗證。

**DON'T-5 的失敗故事**：Task primitive 變成任務管理系統

*場景*：你在 task 裡加了 `subtasks[]`、`dependencies[]`、`estimated_hours`。

*6 個月後*：每個想用 SIC-JS 的 agent 都要先建一個 task graph，然後在記錄 SIC-JS 之前先解析 dependencies。心智負擔從「記錄你在做什麼」變成「先管理你的任務系統」。

*1 年後*：另一個更簡單的格式出現（比如 agent-state.json，只有 5 個欄位），這個格式用的人越來越多，SIC-JS 在「簡單場景」的市場拱手相讓。

*3 年後*：SIC-JS 的 task 功能只有需要 complex workflow 的人才用，對於 80% 需要「只是記一下我在做什麼」的場景，SIC-JS 成了 overkill。

**DON'T-3 的失敗故事**：官方 validator 成為必需的中心

*場景*：你把官方的驗證服務 `https://api.sic-sit.com/validate` 整合進了 SIC-JS 的推薦工作流，讓各種 example 都展示呼叫這個 API。

*1 年後*：大部分新用戶的 agent 都依賴這個 endpoint。

*2 年後*：`sic-sit.onrender.com` 因為費用或其他原因下線 24 小時。所有依賴它的 agent 全部失敗。使用者開始問「有沒有備用的 validator」。

*3 年後*：即使服務恢復，信任已經受損。「SIC-JS 依賴一個中心服務」成了 SIC-JS 的弱點標籤，在技術選型會議上被用來 argue 不採用。

---

## 十二、量化的活系統指標（Loop 4 補）

上一版的指標是定性的。加上數字 baseline：

### 正向指標（健康生態的信號）

| 指標 | 1 年內的健康值 | 3 年內的健康值 |
|------|---------------|---------------|
| 獨立 validator 實作語言數 | ≥ 2 | ≥ 4 |
| GitHub Issues 裡的「外部人開的 schema 討論」 | ≥ 5 | ≥ 30 |
| 非 IMCC 成員發表的 SIC-JS 相關文章/研究 | ≥ 1 | ≥ 10 |
| 有人用 SIC-JS 做了但 IMCC 沒有指定的應用 | ≥ 1 | ≥ 5 |
| schema 版本在一年內沒有 major 變動 | ✅ | ✅ |

### 負向指標（衰老信號）

| 指標 | 警戒線 |
|------|--------|
| 核心 schema 在 6 個月內升了 2 次 major version | 🔴 過度不穩定 |
| 80% 以上的實作都在用官方 toolkit 的官方版本 | 🔴 生態不夠多元 |
| CONFLICT WITH REFERENCE 標記從未在任何代碼裡出現 | 🔴 沒有人在認真用 |
| spec 沒有外部語言版本（只有中文）| 🟡 可達性問題 |
| token efficiency A/B 實驗 3 年後還沒有數據 | 🟡 C2 條件岌岌可危 |

---

## 十三、完整決策樹（Loop 4 深化，加入治理維度）

```
有一個新需求出現了
│
├── Q1：需要新的本體論概念嗎？
│   （無法用現有六個 primitive 的任何組合表達）
│   YES → v4.0 候選（三方審議 + 公開評論期 30 天 + 安安最終裁定）
│   NO ↓
│
├── Q2：需要改現有欄位的語義（不只是格式）嗎？
│   YES → minor version 候選（向後相容驗證 + 三方確認 + 14 天等待期）
│   NO ↓
│
├── Q3：是行為層的需求嗎？（agent 應該怎麼做，不是記錄應該長什麼樣）
│   YES → 更新 PTGR（自由，不需要 schema 審議）
│   NO ↓
│
├── Q4：是特定平台/商業場景的需求嗎？
│   YES → 進 toolkit profile 或 commercial SDK（自由）
│   NO ↓
│
├── Q5：能用 Optional 欄位加進現有 schema 表達嗎？（不改任何 Required）
│   YES → 考慮 schema patch（向後相容自動成立，但需要說明為什麼是 Optional 不是 Required）
│   NO ↓
│
└── Q6：這個需求有多少獨立的外部使用者提出過？
    < 3 人 → 等，收集更多 field evidence
    ≥ 3 人 → 進入正式審議流程
```

加入治理維度後，決策樹的 Q6 讓「有多少人真的需要這個」成為進入審議的門檻，不是「IMCC 內部覺得有用」。

---

## 結語：這份文件本身的地位

這份文件是 SIC-JS Toolkit 的設計哲學文件，不是技術規格。技術規格有 spec 和 schema，那些是法律文件。這份文件是哲學文件——它說明為什麼技術規格長成那個樣子，以及未來的技術決策應該用什麼判斷標準。

哲學文件可以演化，可以被推翻，可以有更好的版本取代。技術規格的每次改動都有成本，哲學文件的每次改動是免費的。

把哲學放在哲學的地方，把技術放在技術的地方——這本身就是活系統設計的一部分。

---

*SIC-SIT｜Infinite Game Bureau*
*v2 · 四輪 Loop 自檢 · 2026-06-10*
*補強項：形式化層級判斷標準、surface area、版本協商、standard vs product、治理結構、外部類比深入分析、Worse is Better、三個充要條件、失敗故事、量化指標、完整決策樹*
