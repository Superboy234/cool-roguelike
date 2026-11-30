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
- 裝備鍛造強化（`MAX_UPGRADE_LEVEL = 5`、`upgrade_cost()` 與單調可控成長）、背包 `D` 分解取得 `salvage_materials`、營火選項 `3` 鍛造強化已裝備武器／護甲／飾品、商店 0 金幣帶背包裝備即可入店以 `s` 變賣裝備，全流程採 22 個具語意鍵 Notice。
- 4 組 2 件套裝共鳴（`crusader` 聖殿騎士、`shadow_stalker` 暗影行者、`arcane_scholar` 奧術學者、`thorn_guard` 荊棘衛士），經 `Player.active_sets()`／`active_set_bonuses()` 整合入 `get_stat()` 與 `has_flag()` 單一出口；角色與背包選單完整顯示素材與套裝共鳴。
- 武器元素（`player.weapon.element`）接入普通攻擊元素相剋（附魔優先）。
- 職業系統無終端拆分（`roguelike/domain/jobs.py` + `roguelike/ui/jobs.py`，根目錄 `jobs.py` 保留薄轉接），起始裝備深拷貝防模板污染；六大職業成長率 `growth_rates` 正式接入升級與檢查點，法師被動 `ancient_tome` 生效（天賦選項上限 6）。
- Meta 商店與職業成就閉環：購買刺客／聖騎／死靈立即觸發對應成就並顯示提示，且 `Profile.sync_job_achievements()` 於結算時為既有 v3 舊存檔補發已解鎖職業成就（保留 `peformed_ac` 相容）。
- 90 項回歸／整合測試；含 `tests/test_run_checkpoints.py`（4 項）與 `tests/test_build_progression.py`（4 項）。
- 已發布 v0.1.0（原始碼）、v0.1.1（初版 Windows 可攜版）與 v0.2.0（含方案 1 檢查點續玩與方案 2 構築／鍛造／套裝／六職業差異化完整升級之原始碼與 Windows x64 免安裝可攜版）。

Windows 打包：
- windows_entry.py 為 PyInstaller 主控台入口，預設存檔在 EXE 旁的 saves/。
- requirements-build.txt、scripts/build_windows.ps1 可重建單檔 EXE、ZIP 和 SHA256SUMS。
- scripts/smoke_windows.py 只複製 EXE 到臨時目錄，移除 PATH 中的 Python，驗證中文、存檔、讀檔與檢查點暫存續玩／物品欄。
- artifacts/ 為忽略的建置產物；Release ZIP 不含個人存檔或虛擬環境。
- 這是主控台遊戲，須保留 console 與 QTE，不要改成 windowed 建置。
- 打包使用 Windows x64 Python 3.14.6、PyInstaller 6.22.3；EXE 約 13.3 MB。
- EXE 已在無 Python PATH、不同工作目錄驗證啟動／讀寫存檔／檢查點續玩，並以真實 Windows PTY 完成 QTE 戰鬥、升級、獎勵及撤退結算；無參數啟動的結束等待也已驗證。

目前限制：
- 單局檢查點採選路前／層末安全邊界儲存，房間進行中（例如戰鬥回合內）不支援中斷後回溯該房內進度。
- 部分舊探索 Notice 仍使用位置參數，事件選項文案尚未完全移出 domain，之後可隨方案 3 逐步語意化。
- POSIX QTE 後端尚未實機驗證；Windows 二進位未做程式碼簽章。
- 方案 3（敵人意圖預告、防禦彈反 QTE、百層五大區域生態與首領機制差異化）尚未實作，可作為下一階段主軸。

請依據現況提出 3 個有先後順序的下一階段選項，分別說明玩家收益、影響模組、風險與驗收方式，推薦其中一個。優先考慮穩定性、可維護性與遊玩體驗；不要為了重構再造一套平行引擎。保持存檔相容，平衡變更與結構變更分開，測試集中於關鍵整合流程。規劃後等待我選方向。

驗證指令：
  .\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -q
  .\.venv\Scripts\python.exe -m compileall -q -l .
  .\.venv\Scripts\python.exe -m compileall -q roguelike tests scripts
  .\.venv\Scripts\python.exe -X utf8 tests/manual_combat.py full
  .\.venv\Scripts\python.exe -X utf8 scripts/smoke_windows.py

---
