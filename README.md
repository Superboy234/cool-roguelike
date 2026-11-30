# 深淵遠征 · Cool Roguelike

以繁體中文終端介面操作的 Python Roguelike：探索隨機地城、掌握 QTE 時機，透過跨局成長挑戰 100 層。

## 特色

- 隨機路線、八種事件、營火（休息／鍛造強化）、寶箱、商店（購買／變賣裝備）與首領。
- 回合戰鬥搭配即時 QTE、技能、武器元素相剋、狀態效果與遺物。
- 六大職業差異化成長率與專屬被動、裝備詞綴、4 組 2 件套裝共鳴、裝備分解與強化（最高 `+5`）、升級選擇與 Meta 成就永久成長。
- 獨立存檔槽、種子、路線紀錄、檢查點暫存續玩及存檔失敗重試。
- 可無終端執行的戰鬥、探索與職業建構引擎，介面透過行動、事件及請求交換資料。

## 開始遊玩

**Windows 直接玩**：到 [GitHub Releases](https://github.com/Superboy234/cool-roguelike/releases) 下載 Windows x64 ZIP，解壓後雙擊 `CoolRoguelike.exe`。已內含 Python，不需另裝。存檔位於 EXE 旁的 `saves/`；更新時保留該資料夾。詳細操作見 [Windows 說明](docs/WINDOWS_README.txt)。

以下為從原始碼執行的方式。

需要 Python 3.10 以上。Windows 請使用 PowerShell 或 Windows Terminal，QTE 需要互動終端。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py --slot demo --seed 42
```

macOS／Linux 可用 `.venv/bin/python` 執行相同指令；POSIX 即時輸入後端尚未實機驗證。

選路時輸入數字，或使用 `M` 查看角色、鍛造素材與套裝共鳴（`M` 內再輸入 `I` 可比較、按 `E` 手動換裝或按 `D` 分解為鍛造素材）、`P` 喝藥水、`H` 查看紀錄、`S` 暫存檢查點離開、`?` 查看說明、`Q` 撤退結算。營火可選 `3` 消耗素材鍛造強化已裝備武器／護甲／飾品；商店可按 `S` 變賣背包裝備（身上 0 金幣且背包有裝備亦可入店變賣）。戰鬥中的 `A/S/D/H/I/R` 分別為攻擊、技能、防禦、藥水、分析及逃跑；部分遭遇不可逃跑。QTE 使用 Enter。

```powershell
python main.py --help
python main.py --slot another --save-dir saves --debug
```

種子須配合同樣選擇與 QTE 結果才能重播。個人資料位於 `saves/profile_<slot>.json`，暫存中的單局檢查點獨立存放於 `saves/run_<slot>.json`（於選路前與樓層休息處可透過 `S` 暫存，結算後自動清除），兩者均不包含在原始碼包中。

## 開發與驗證

```powershell
python -X utf8 -m unittest discover -s tests -q
python -m compileall -q -l .
python -m compileall -q roguelike tests scripts
python -X utf8 tests/manual_combat.py full
```

目前有 90 項測試；最後一條指令會啟動使用臨時存檔的互動驗證流程。v0.2.0 已於 Windows 實機驗證 QTE、戰鬥、探索、獎勵、營火鍛造、商店買賣、背包分解換裝、套裝共鳴、職業成長與成就閉環、檢查點續玩及結算。

在 Windows 建置可攜 EXE：安裝 `requirements-build.txt` 後執行 `powershell -ExecutionPolicy Bypass -File scripts/build_windows.ps1`。輸出 EXE、ZIP 與 SHA256 校驗檔位於 `artifacts/windows/`，不加入 Git。這是主控台遊戲，建置時須保留 console。

## 架構

| 目錄 | 責任 |
| --- | --- |
| `roguelike/domain/` | 角色、職業、裝備與套裝、戰鬥、探索、房間、事件、獎勵與永久進度規則 |
| `roguelike/application/` | 單局生命週期與結算 |
| `roguelike/infrastructure/` | JSON 存檔、檢查點、QTE 即時輸入與亂數範圍 |
| `roguelike/ui/` | 終端選擇、職業／背包顯示、Meta 商店及事件文字 |
| `tests/` | 回歸、整合與手動驗證入口 |

完整契約與限制請參閱 [專案指引](docs/PROJECT_GUIDE.md)，貢獻規範見 [AGENTS.md](AGENTS.md)。

需要讓另一個 agent 接手規劃時，可使用 [交接提示詞](docs/AGENT_HANDOFF.md)。
