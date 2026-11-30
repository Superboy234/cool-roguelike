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
- application/session.py：RunState、探索紀錄、單局與結算。
- infrastructure/：JSON、備份、原子替換、QTE 輸入與亂數範圍。
- rooms.py、events.py、application/encounters.py：舊 API 薄轉接，沒有另一套規則。

領域層不得匯入終端、Rich 或舊遊戲模組。純客戶端使用 domain.player.Player；main.py 組裝亂數、角色與引擎。

## 探索引擎

ExplorationEngine(player, rng=random.Random(seed)) 提供：

- routes(floor, step)：產生路線。
- enter(room, floor)：單間房流程，回傳 (alive/dead, kills)。
- floor(floor_number)：四間房、樓層休息及離開選擇，回傳 complete/dead/quit。

操作是 generator：先 next(operation)，之後 operation.send(answer)；StopIteration.value 為結果。

| 產出 | 回覆 |
| --- | --- |
| Notice(kind, data) | 顯示／記錄後送 None |
| RouteChoice | 零起算路線索引或 quit |
| Choice | 字串選項；商店0離開 |
| Pause | 確認後送 None |
| UpgradeChoice | 零起算升級索引 |
| BattleRequest | 驅動其 BattleEngine 至終局，再送 outcome |
| RoomResolved | 記錄完成房間後送 None |
| FloorChoice | complete 或 quit |
| BattleEvent | 顯示／記錄後送 None |

未完成戰鬥不能假報 win 領獎。引擎統計 completed_rooms/kills，阻止同時進入另一間房。操作逐步修改角色；關閉 generator 不回滾已修改數值，也不支援中途序列化。不可重放已消費操作。中斷時僅已完成房間納入探索紀錄。

升級使用 Player.gain_exp_steps 的單一規則，遇到候選才暫停。終端驅動器在 finally 關閉流程及戰鬥。

## 共用亂數

main 建立一個 Random(seed)，傳入職業選擇及 RunState。探索引擎沿用它，路線、事件、商店價格、敵人、裝備詞綴、升級、掉落、戰鬥及 QTE 物理參數皆共用該來源。巢狀 QTE 使用 scoped context，結束後還原。

工廠未提供 rng 時，舊 API 仍保留全域亂數預設；新流程必須顯式傳入。相同種子、決策與 QTE 結果才能重播，實際按鍵時間會影響結果。本輪不再對全域 random.seed 寫入，故不保證與重構前同種子的路線一致。

## 戰鬥、角色與存檔契約

BattleEngine 接受 Action，回傳 kind/data 事件；begin_turn 不重複推進，無效行動不觸發敵方階段。結束或中斷時 close 清理暫時狀態。純 Player.gain_exp 可注入選擇器與 rng，未提供選擇器時採第一個候選；互動轉接會顯示選單。

QTE 使用單調時鐘、Windows msvcrt 或 POSIX cbreak/select。非互動 stdin 明確報錯，未按鍵逾時為 miss，離開時還原主控台模式與游標。Windows 已實測，POSIX 尚未實機驗證。

RunSettlement 在副本上只計算一次獎勵，儲存失敗重試同一份結果，畫面失敗不再發獎。損壞存檔停止啟動；寫入錯誤向上回報。寫入前備份，再以暫存檔替換。保留原 JSON 欄位及 peformed_ac 拼字。saves/ 不提交。此機制不支援同槽多程序寫入、斷電續玩或交易回滾。

## 開發指令

使用 Python 3.10 以上：

    python -m venv .venv
    .venv/Scripts/python.exe -m pip install -r requirements.txt
    .venv/Scripts/python.exe main.py --slot demo --seed 42
    .venv/Scripts/python.exe -X utf8 -m unittest discover -s tests -q
    .venv/Scripts/python.exe -m compileall -q -l .
    .venv/Scripts/python.exe -m compileall -q roguelike tests

CLI 支援 --slot、--seed、--save-dir、--debug。選路 M 角色、P 藥水、H 紀錄、? 說明、Q 撤退；每五層首領，第100層結束遠征。存檔失敗按 R 重試。

## 本輪驗證（2026-11-30）

只新增三個探索整合測試：所有房間與八種事件的三個顯示選項、固定種子連續房間／完整樓層重播、匯入隔離與未完成戰鬥不能領獎。測試禁止 input/print，驗證全域亂數狀態不變；既有測試同步遷移，總計82項通過。並非窮舉全部機率分支。

Windows 真實 PTY 使用主遊戲 seed42 與臨時存檔：建立戰士、完成隨機敵人戰鬥、取得10金幣、查看紀錄、進入商店、撤退結算。確認完成2間房、擊殺1、進度儲存成功，程序結束碼0。未修改個人進度。

## 後續方向

Windows 可攜版：入口為 windows_entry.py，打包腳本 scripts/build_windows.ps1，建置依賴 requirements-build.txt。產物在忽略的 artifacts/windows/，包含 EXE、ZIP 與 SHA256SUMS。預設存檔在 EXE 旁，無參數啟動結束後等待 Enter。scripts/smoke_windows.py 將單獨 EXE 複製到臨時目錄，移除 Python PATH，驗證啟動、中文、預設／指定存檔與重讀；Windows PTY 也已以 EXE 實測 QTE 戰鬥、升級及結算。詳細操作見 WINDOWS_README.txt，接手規劃提示詞見 AGENT_HANDOFF.md。

若需中途續玩，須實作可序列化狀態機及亂數狀態存檔。敘事 Notice 的位置參數可逐步改為具語意欄位；另可補 POSIX 實機驗證，以及房間未完成時的即時擊殺紀錄。
