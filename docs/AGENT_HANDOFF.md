# 給下一個 agent 的規劃提示詞

將下列內容交給 agent：

---

你接手的是「深淵遠征 / Cool Roguelike」，繁體中文終端 Python Roguelike。
本機專案：C:\Users\test\Documents\Projects\Small project collection\Cool rougelike
GitHub：https://github.com/Superboy234/cool-roguelike （私人倉庫，使用目前已登入帳號）。

請先讀 AGENTS.md、README.md 與 docs/PROJECT_GUIDE.md，再以目前檔案及 Git 狀態確認現況，不要只依賴本摘要。先規劃下一階段，不要自行推送、發 Release 或加入大量測試。

已完成：
- 純 Player 資料／成長與互動介面拆分。
- 無終端 BattleEngine，技能、遺物、回合流程及 BattleEvent(kind/data)。
- 無終端 ExplorationEngine，房間、八種事件、獎勵與樓層流程透過 generator 請求介面決策。
- 同一局注入共用 Random，涵蓋探索、工廠、成長、戰鬥及 QTE。
- 結算只計算一次，存檔失敗重試同一結果；損壞存檔明確報錯。
- Windows 即時 QTE 輸入、連打、逾時與 Ctrl+C 後恢復輸入已實測。
- 安全檢查點中途存檔與續玩（`saves/run_<slot>.json`，RouteChoice／FloorChoice 雙安全邊界，含 `rng.getstate()` 確定性還原與損壞檔保護，完全沿用 `ExplorationEngine` 與 v3 `profile_<slot>.json` 相容）。
- 房間完成前中斷可透過 `ExplorationEngine.unreported_kills` 保留該房已發生擊殺且不重複計入；區分第 100 層真通關與撤退（新增向後相容的 `total_retreats`）。
- 修復 `M -> I` 物品欄崩潰，補齊互動背包比較與手動換裝（`roguelike/ui/player.py`）、統一遺物中文名稱顯示，並修正 Python 3.11+ 下 `Slot`/`Tier` Enum 的字串格式化。
- 86 項回歸／整合測試；本階段新增 4 項關鍵整合測試（`tests/test_run_checkpoints.py`）。
- 原始碼已發布 v0.1.0；Windows x64 可攜版為 v0.1.1（本機已完成方案 1 升級並待主人確認後決定是否提交／發布）。

Windows 打包：
- windows_entry.py 為 PyInstaller 主控台入口，預設存檔在 EXE 旁的 saves/。
- requirements-build.txt、scripts/build_windows.ps1 可重建單檔 EXE、ZIP 和 SHA256SUMS。
- scripts/smoke_windows.py 只複製 EXE 到臨時目錄，移除 PATH 中的 Python，驗證中文、存檔與讀檔。
- artifacts/ 為忽略的建置產物；Release ZIP 不含個人存檔或虛擬環境。
- 這是主控台遊戲，須保留 console 與 QTE，不要改成 windowed 建置。
- 打包使用 Windows x64 Python 3.14.6、PyInstaller 6.22.3；EXE 約 13.3 MB。
- EXE 已在無 Python PATH、不同工作目錄驗證啟動／讀寫存檔，並以真實 Windows PTY 完成 QTE 戰鬥、升級、獎勵及撤退結算；無參數啟動的結束等待也已驗證。

目前限制：
- 單局檢查點採選路前／層末安全邊界儲存，房間進行中（例如戰鬥回合內）不支援中斷後回溯該房內進度。
- 部分舊探索 Notice 仍使用位置參數，事件選項文案尚未完全移出 domain，之後可隨方案 2／3 逐步語意化。
- POSIX QTE 後端尚未實機驗證；Windows 二進位未做程式碼簽章。
- 裝備強化／分解／套裝／元素武器、職業成長率與 `ancient_tome`、敵人意圖與防禦彈反 QTE 尚待方案 2／3 接通。

請依據現況提出 3 個有先後順序的下一階段選項，分別說明玩家收益、影響模組、風險與驗收方式，推薦其中一個。優先考慮穩定性、可維護性與遊玩體驗；不要為了重構再造一套平行引擎。保持存檔相容，平衡變更與結構變更分開，測試集中於關鍵整合流程。規劃後等待我選方向。

驗證指令：
  .\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -q
  .\.venv\Scripts\python.exe -m compileall -q -l .
  .\.venv\Scripts\python.exe -m compileall -q roguelike tests
  .\.venv\Scripts\python.exe -X utf8 tests/manual_combat.py full
  .\.venv\Scripts\python.exe -X utf8 scripts/smoke_windows.py

---
