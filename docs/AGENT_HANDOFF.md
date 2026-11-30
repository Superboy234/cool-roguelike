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
- 82 項回歸／整合測試；最近探索階段只新增三個整合測試。
- 原始碼已發布 v0.1.0；Windows x64 可攜版為 v0.1.1，請以 GitHub Release 實際資產確認。

Windows 打包：
- windows_entry.py 為 PyInstaller 主控台入口，預設存檔在 EXE 旁的 saves/。
- requirements-build.txt、scripts/build_windows.ps1 可重建單檔 EXE、ZIP 和 SHA256SUMS。
- scripts/smoke_windows.py 只複製 EXE 到臨時目錄，移除 PATH 中的 Python，驗證中文、存檔與讀檔。
- artifacts/ 為忽略的建置產物；Release ZIP 不含個人存檔或虛擬環境。
- 這是主控台遊戲，須保留 console 與 QTE，不要改成 windowed 建置。
- 打包使用 Windows x64 Python 3.14.6、PyInstaller 6.22.3；EXE 約 13.3 MB。
- EXE 已在無 Python PATH、不同工作目錄驗證啟動／讀寫存檔，並以真實 Windows PTY 完成 QTE 戰鬥、升級、獎勵及撤退結算；無參數啟動的結束等待也已驗證。

目前限制：
- 探索 generator 不能序列化，中斷不會回滾房間內已發生的數值變更；尚無中途存檔續玩。
- 部分探索 Notice 使用位置參數，之後可改成更明確的語意欄位。
- 房間完成前中斷，尚未回報的擊殺不會加入探索紀錄。
- POSIX QTE 後端尚未實機驗證；Windows 二進位未做程式碼簽章。
- 角色與技能目錄仍有既有繁體中文內容，但引擎不應匯入 Rich 或呼叫 input/print。

請依據現況提出 3 個有先後順序的下一階段選項，分別說明玩家收益、影響模組、風險與驗收方式，推薦其中一個。優先考慮穩定性、可維護性與遊玩體驗；不要為了重構再造一套平行引擎。保持存檔相容，平衡變更與結構變更分開，測試集中於關鍵整合流程。規劃後等待我選方向。

驗證指令：
  .\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -q
  .\.venv\Scripts\python.exe -m compileall -q -l .
  .\.venv\Scripts\python.exe -m compileall -q roguelike tests
  .\.venv\Scripts\python.exe -X utf8 tests/manual_combat.py full
  .\.venv\Scripts\python.exe -X utf8 scripts/smoke_windows.py

---
