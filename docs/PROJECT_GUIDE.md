# 專案指引與架構

## 分層

- domain/player.py：純角色資料、裝備、成長與遺物。根目錄 player.Player 保留互動轉接，顯示位於 ui/player.py。
- domain/battle.py：無終端戰鬥引擎；combat_rules.py、status_effect.py、elements.py 提供規則。BattleEvent 只有 kind/data，ui/battle_events.py 負責文字。
- domain/exploration.py：ExplorationEngine、樓層推進及請求編排。
- domain/room_rules.py：房間分派、營火、商店、陷阱、寶箱。
- domain/event_rules.py：八種既有事件；登錄表 func 現為引擎方法名稱。
- domain/reward_rules.py：遭遇、物品、裝備掉落與戰鬥獎勵。
- domain/exploration_types.py：介面交換的請求與通知。
- ui/exploration_driver.py：選擇、QTE、互動請求驅動。exploration.py 顯示狀態及快捷鍵，exploration_messages.py 保存敘事與提示模板。
- application/session.py：RunState、RunSnapshot、探索紀錄、單局生命週期與結算。
- infrastructure/：JSON 檔案（profiles.py 與獨立的 run_checkpoints.py）、備份、原子替換、QTE 輸入與亂數範圍。
- rooms.py、events.py、application/encounters.py：舊 API 薄轉接，沒有另一套規則。

領域層不得匯入終端、Rich 或舊遊戲模組。純客戶端使用 domain.player.Player；main.py 組裝亂數、角色與引擎。

## 探索引擎

ExplorationEngine(player, rng=random.Random(seed)) 提供：

- routes(floor, step)：產生路線。
- enter(room, floor)：單間房流程，回傳 (alive/dead, kills)。
- floor(floor_number, ..., start_step=1, initial_options=None, resume_floor_end=False)：四間房、樓層休息及離開選擇，回傳 complete/dead/quit/suspend。

操作是 generator：先 next(operation)，之後 operation.send(answer)；StopIteration.value 為結果。

| 產出 | 回覆 |
| --- | --- |
| Notice(kind, data) | 顯示／記錄後送 None |
| RouteChoice | 零起算路線索引、quit 或 suspend |
| Choice | 字串選項；商店0離開 |
| Pause | 確認後送 None |
| UpgradeChoice | 零起算升級索引 |
| BattleRequest | 驅動其 BattleEngine 至終局，再送 outcome |
| RoomResolved | 記錄完成房間後送 None |
| FloorChoice | complete、quit 或 suspend |
| BattleEvent | 顯示／記錄後送 None |

未完成戰鬥不能假報 win 領獎。引擎統計 completed_rooms/kills 與中斷房間尚未回報的 unreported_kills，阻止同時進入另一間房。操作逐步修改角色；關閉 generator 不回滾已修改數值，亦不直接序列化執行中的 generator，而是於 RouteChoice／FloorChoice 安全檢查點將 RunState、角色與 rng.getstate() 存成版本化 RunSnapshot（saves/run_<slot>.json）。不可重放已消費操作。中斷時僅已完成房間納入探索紀錄，但房間內已發生的擊殺會透過 unreported_kills 保留至結算。

升級使用 Player.gain_exp_steps 的單一規則，遇到候選才暫停。終端驅動器在 finally 關閉流程及戰鬥。

## 共用亂數

main 建立一個 Random(seed)，傳入職業選擇及 RunState。探索引擎沿用它，路線、事件、商店價格、敵人、裝備詞綴、升級、掉落、戰鬥及 QTE 物理參數皆共用該來源。巢狀 QTE 使用 scoped context，結束後還原。

工廠未提供 rng 時，舊 API 仍保留全域亂數預設；新流程必須顯式傳入。相同種子、決策與 QTE 結果才能重播，實際按鍵時間會影響結果。本輪不再對全域 random.seed 寫入，故不保證與重構前同種子的路線一致。

## 戰鬥、角色與存檔契約

BattleEngine 接受 Action，回傳 kind/data 事件；begin_turn 不重複推進，無效行動不觸發敵方階段。結束或中斷時 close 清理暫時狀態。純 Player.gain_exp 可注入選擇器與 rng，未提供選擇器時採第一個候選；互動轉接會顯示選單。

QTE 使用單調時鐘、Windows msvcrt 或 POSIX cbreak/select。非互動 stdin 明確報錯，未按鍵逾時為 miss，離開時還原主控台模式與游標。Windows 已實測，POSIX 尚未實機驗證。

RunSettlement 在副本上只計算一次獎勵，儲存失敗重試同一份結果，畫面失敗不再發獎。損壞存檔或損壞檢查點皆停止啟動並保留原檔；寫入錯誤向上回報。寫入前備份，再以暫存檔替換。保留原 JSON 欄位及 peformed_ac 拼字；`PlayerStats.total_retreats` 預設為 0，區分第 100 層通關與撤退。單局檢查點獨立存放於 `saves/run_<slot>.json`，暫離不觸發結算，結算儲存成功後自動清除。saves/ 不提交。此機制不支援同槽多程序寫入或單房內斷電回滾。

## 開發指令

使用 Python 3.10 以上：

    python -m venv .venv
    .venv/Scripts/python.exe -m pip install -r requirements.txt
    .venv/Scripts/python.exe main.py --slot demo --seed 42
    .venv/Scripts/python.exe -X utf8 -m unittest discover -s tests -q
    .venv/Scripts/python.exe -m compileall -q -l .
    .venv/Scripts/python.exe -m compileall -q roguelike tests

CLI 支援 --slot、--seed、--save-dir、--debug。選路 M 角色與物品欄（M 內按 I 換裝）、P 藥水、H 紀錄、S 暫存離開、? 說明、Q 撤退；每五層首領，第100層結束遠征。存檔失敗按 R 重試。

## 本輪驗證（2026-11-30）

新增 4 項遠征續玩與可靠性整合測試（tests/test_run_checkpoints.py）：RouteChoice 與 FloorChoice 雙邊界暫存續玩與連續探索 100% 確定性等價、CLI 暫存／續玩／物品欄／結算清理與損壞檢查點保護、房間中斷即時保留擊殺且不重複計算、互動背包比較換裝與完整遺物中文名稱顯示；總計 86 項測試通過。

Windows 真實環境已驗證 v3 個人檔唯讀相容、獨立 EXE 無 Python PATH 啟動／讀寫存檔／暫存續玩／背包與撤退結算，未修改個人進度。

## 後續方向

Windows 可攜版：入口為 windows_entry.py，打包腳本 scripts/build_windows.ps1，建置依賴 requirements-build.txt。產物在忽略的 artifacts/windows/，包含 EXE、ZIP 與 SHA256SUMS。預設存檔在 EXE 旁，無參數啟動結束後等待 Enter。scripts/smoke_windows.py 將單獨 EXE 複製到臨時目錄，移除 Python PATH，驗證啟動、中文、預設／指定存檔、重讀與檢查點暫存續玩。詳細操作見 WINDOWS_README.txt，接手規劃提示詞見 AGENT_HANDOFF.md。

下一步可依序推進：裝備鍛造／分解／套裝與職業差異化（方案 2），以及敵人意圖預告／防禦彈反 QTE／百層五大區域生態（方案 3）；另可逐步將舊事件 Notice 位置參數改為語意欄位並補 POSIX 實機驗證。
