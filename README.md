<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/media/hero-dark.webp">
  <img src="docs/media/hero-light.webp" width="100%" alt="深淵遠征 Cool Roguelike：一條條戰鬥節奏條往下疊成深淵，中央是金色判定區，最上層旁寫著「抓準時機！」。左側以文字列出第 2 到 5 層的房間，更深的樓層以色塊表示。標語：100 層地城、時機戰鬥、永久成長。">
</picture>

<sub>圖中房間取自自動試玩的示範局（種子 42），深淵畫面為示意。</sub>

**繁體中文** | [English](README.en.md)

# 深淵遠征 · Cool Roguelike

[![GitHub Release](https://img.shields.io/github/v/release/Superboy234/cool-roguelike)](https://github.com/Superboy234/cool-roguelike/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Rich TUI](https://img.shields.io/badge/UI-Rich%20TUI-1F6FEB)
![Platform Windows](https://img.shields.io/badge/Platform-Windows%2010%2F11%20x64-0078D6)

一款以繁體中文終端介面（TUI）打造的 Python Roguelike 地城冒險遊戲：探索隨機分支路線、在回合制戰鬥中掌握即時 QTE（Action Command）時機、搭配六大職業、裝備鍛造與套裝共鳴，透過跨局 Meta 永久成長挑戰 100 層深淵。內建零終端依賴的無頭（Headless）戰鬥與探索引擎，並提供免安裝 Windows x64 可攜版執行檔。

> **English Summary** — *Cool Roguelike (Abyss Expedition)* is a Traditional Chinese terminal roguelike built with Python 3.10+ and Rich. It combines turn-based RPG dungeon crawling (100 floors, bosses every 5 floors, 8 random events) with real-time QTE action commands, 6 distinct classes, elemental weaknesses, equipment forging (up to `+5`) and 2-piece set bonuses, meta-progression unlocks, deterministic seeded runs, mid-run checkpoint saves, and a clean-architecture headless combat & exploration engine. Portable Windows x64 `.exe` builds are available in Releases. Full English documentation: [README.en.md](README.en.md).

<a href="docs/media/promo.mp4"><img src="docs/media/promo-preview.webp" width="100%" alt="動畫預覽：圓點掃過節奏條，在金色區按下 Enter 命中，節奏條隨即展開成一百層的深淵，經過蓄力、連打、平衡、路徑四種技能挑戰後一路下墜到第 100 層。"></a>

<sub>點圖觀看有聲完整版。戰鬥、技能與百層路線剪輯自兩段自動操作的示範局（種子 42）與技能示範，節奏條與部分血條依遊戲程式重繪，深淵畫面為示意。</sub>

## 目錄

- [遊戲特色](#遊戲特色)
- [快速開始](#快速開始)
- [操作指南](#操作指南)
- [職業與套裝系統一覽](#職業與套裝系統一覽)
- [引擎架構與無頭介面](#引擎架構與無頭介面)
- [開發、測試與 Windows 打包](#開發測試與-windows-打包)
- [常見問題（FAQ）](#常見問題faq)
- [延伸閱讀與開發文件](#延伸閱讀與開發文件)
- [授權條款](#授權條款)

## 遊戲特色

- **百層隨機地城與分支探索**：每層包含 4 個房間與層間休息選擇，每 5 層迎戰強大首領，終極目標挑戰第 100 層。涵蓋一般戰鬥、菁英戰、營火、寶箱、稀有寶箱、商店、陷阱、首領與 8 種隨機事件（詭異石像、流浪旅人、詛咒書頁、遺忘之泉、廢棄軍械庫、賭徒小惡魔、坍塌通道、發光蘑菇洞）。
- **回合制戰鬥 × 即時終端 QTE**：戰鬥中整合單段、雙段、連斬、招架以及蓄力、連打、縮圈對焦、平衡、攔截、路徑、掩護與複合技等即時 Action Command 機制，並結合 6 種元素相剋（物理、火、冰、毒、聖、暗）、技能冷卻、狀態效果與遺物效果。
- **六大差異化職業與構築深化**：戰士、遊俠、法師、刺客、聖騎與死靈法師各自擁有獨立基礎數值、專屬成長率（`growth_rates`）、起始裝備／技能與專屬被動遺物。
- **裝備詞綴、鍛造強化與套裝共鳴**：8 階裝備稀有度（垃圾至神話）與隨機詞綴；支援背包比較、手動換裝、分解裝備獲取鍛造素材、於營火鍛造強化裝備（最高 `+5`）、於商店變賣背包裝備（0 金幣攜帶裝備亦可入店），並支援 4 組 2 件套裝共鳴效果。
- **跨局 Meta 永久成長與成就系統**：結算後透過靈魂碎片於 Meta 商店購買永久屬性與天賦選項強化、13 種永久遺物及解鎖進階職業，並提供 11 項成就追蹤與舊 v3 存檔職業成就補發閉環。
- **獨立存檔槽、種子重播與檢查點續玩**：支援多存檔槽（`--slot`）、數字或文字確定性共用亂數種子（`--seed`）、探索路線紀錄、選路前與樓層休息處的單局檢查點暫存續玩（`saves/run_<slot>.json`），以及備份、原子替換與存檔失敗重試機制。
- **無頭（Headless）引擎與分層架構**：領域層（`roguelike/domain/`）完全不依賴終端或 Rich，提供可獨立驅動的 `BattleEngine` 與協程式 `ExplorationEngine`，方便自動化測試或對接其他前端介面。

## 快速開始

### 方式一：Windows 免安裝可攜版（推薦）

1. 前往 [GitHub Releases](https://github.com/Superboy234/cool-roguelike/releases) 下載最新 Windows x64 ZIP 發行包（`cool-roguelike-windows-x64.zip`）或獨立執行檔 `CoolRoguelike.exe`（隨附 `SHA256SUMS.txt` 供校驗）。
2. 將壓縮檔解壓至可寫入的資料夾，直接雙擊 `CoolRoguelike.exe` 即可開始遊玩，已內含 Python 與所有執行依賴，不需額外安裝環境。
3. 建議於 Windows 10／11 x64 環境使用 Windows Terminal 或 PowerShell 執行。預設存檔位於 EXE 同目錄的 `saves/` 資料夾；更新版本時請保留該資料夾。詳細說明見 [docs/WINDOWS_README.txt](docs/WINDOWS_README.txt)。

### 方式二：從原始碼執行（Python 3.10+）

需要 **Python 3.10 以上**（僅依賴 `rich>=13,<15`）。Windows 請使用 PowerShell 或 Windows Terminal，QTE 需要互動式終端輸入。

```powershell
git clone https://github.com/Superboy234/cool-roguelike.git
cd cool-roguelike
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py --slot demo --seed 42
```

macOS／Linux 可透過 `.venv/bin/python` 執行相同指令；需注意 POSIX 即時輸入後端（`cbreak/select`）目前尚未經實機驗證。

### 常用命令列參數

`main.py` 與 `CoolRoguelike.exe` 支援以下參數：

| 參數 | 預設值 | 說明 |
| --- | --- | --- |
| `--slot <名稱>` | `default` | 指定獨立存檔槽（英數字、`_`、`-`） |
| `--seed <種子>` | 隨機產生 | 指定冒險種子；純數字直接沿用，文字會經 CRC32 轉為固定種子 |
| `--save-dir <目錄>` | `saves`（可攜版為 EXE 旁 `saves`） | 指定存檔與檢查點存放目錄 |
| `--debug` | 關閉 | 發生探索錯誤時顯示完整 Python 追蹤資訊 |
| `--help` | — | 顯示命令列說明 |

```powershell
python main.py --help
python main.py --slot another --save-dir saves --debug
.\CoolRoguelike.exe --slot demo --seed 42
```

## 操作指南

### 探索、背包與營火／商店

| 場景 | 按鍵 | 說明 |
| --- | --- | --- |
| 選路介面 | 數字鍵 / `Enter` | 選擇前進房間 |
| 選路介面 | `M` | 開啟角色狀態、鍛造素材與套裝共鳴（進入後可按 `I` 比較背包、`E` 手動換裝、`D` 分解裝備取得鍛造素材） |
| 選路介面 | `P` / `H` / `?` | 喝藥水回復生命 / 查看探索紀錄 / 開啟操作說明 |
| 選路介面／層間休息 | `S` | 暫存單局檢查點（`saves/run_<slot>.json`）並安全離開，下次開啟同槽可續玩 |
| 選路介面／層間休息 | `Q` | 撤退並立即結算本局獎勵 |
| 營火房間 | `1` / `2` / `3` | 休息回復或選擇 `3` 消耗鍛造素材強化已裝備武器／護甲／飾品（最高 `+5`） |
| 商店房間 | 數字鍵 / `S` / `0` | 購買裝備與補給、`S` 變賣背包裝備（身上 0 金幣且背包有裝備時亦可進入變賣）、`0` 離開 |

### 戰鬥指令與 QTE

| 按鍵 | 行動 | 說明 |
| --- | --- | --- |
| `A` | 普通攻擊 | 觸發即時 QTE，並依附魔或武器元素套用屬性相剋倍率 |
| `S` | 施放技能 | 選擇已習得技能，搭配對應 QTE 模式與冷卻回合 |
| `D` | 防禦 | 降低敵方傷害並調整戰術節奏 |
| `H` | 使用藥水 | 消耗藥水恢復生命值 |
| `I` | 分析敵人 | 檢視敵方屬性與元素弱點（不消耗回合與毒傷計時） |
| `R` | 逃跑 | 嘗試脫離戰鬥（首領戰或特定遭遇不可逃跑） |
| `Enter` | QTE 確認鍵 | 於即時進度條或動作指令判定區間內按下 `Enter` 提升倍率 |

### 存檔與檢查點

- 永久個人資料儲存於 `saves/profile_<slot>.json`；暫存中的單局檢查點獨立存放於 `saves/run_<slot>.json`（於選路前與樓層休息處按 `S` 暫存，結算儲存成功後自動清除）。兩者皆不收錄於原始碼儲存庫中。
- 寫入存檔前會建立備份並以原子替換更新；若寫入發生 `OSError`，可於終端按 `R` 重試儲存同一份結算結果，不會重複發放獎勵。

## 職業與套裝系統一覽

### 六大職業

| 職業 | 內部 ID | 解鎖條件 | 定位與特色 | 成長率傾向（HP / ATK / DEF） |
| --- | --- | --- | --- | --- |
| 戰士 | `warrior` | 預設解鎖 | 高生命與防禦，起始裝備長劍與鍛鐵鎧甲，自帶鐵壁之心 | 1.2 / 1.0 / 1.2 |
| 遊俠 | `ranger` | 到達第 5 層 | 高速度與暴擊，起始裝備獵人弓與加固皮甲，自帶幸運護符 | 0.8 / 1.2 / 0.8 |
| 法師 | `mage` | 到達第 10 層 | 低血高技能爆發，起始自帶古老法典（擴充升級天賦選項） | 0.7 / 1.3 / 0.7 |
| 刺客 | `assassin` | Meta 商店解鎖 | 極致速度與暴擊爆發，起始裝備刺客匕首與陰影指環 | 0.8 / 1.4 / 0.6 |
| 聖騎 | `paladin` | Meta 商店解鎖 | 最高生存力與反傷，起始雙層鐵壁之心與三個聖光／破防技能 | 1.3 / 0.9 / 1.3 |
| 死靈法師 | `necromancer` | Meta 商店解鎖 | 最高攻擊成長率，以靈魂衝擊與靈魂收集器換取關鍵爆發 | 0.6 / 1.5 / 0.6 |

### 四組 2 件套裝共鳴

| 套裝名稱 | 內部 ID | 2 件共鳴效果 |
| --- | --- | --- |
| 聖殿騎士 | `crusader` | 防禦 `+3`、最大生命 `+25`、反傷 `+3` |
| 暗影行者 | `shadow_stalker` | 暴擊率 `+8%`、暴擊倍率 `+0.2`、閃避率 `+5%`、解鎖「殘影反擊」 |
| 奧術學者 | `arcane_scholar` | 攻擊力倍率 `×1.15`、暴擊率 `+6%`、幸運 `+0.05` |
| 荊棘衛士 | `thorn_guard` | 反傷 `+6`、防禦 `+2`、最大生命 `+15` |

## 引擎架構與無頭介面

本專案採分層架構，領域層禁止匯入終端、Rich 或舊根目錄互動模組，可作為純 Python 無頭 Roguelike 引擎嵌入其他介面或自動化測試：

| 目錄／檔案 | 責任說明 |
| --- | --- |
| `roguelike/domain/` | 純領域模型與規則：角色、6 職業、裝備與套裝、元素、技能、天賦、狀態效果、無頭 `BattleEngine` 與 `ExplorationEngine`、房間、8 種事件、獎勵與永久進度 |
| `roguelike/application/` | 單局生命週期（`RunState`、`RunSnapshot`、`play_run`）與具冪等重試保護的 `RunSettlement` 結算 |
| `roguelike/infrastructure/` | JSON 存檔與原子寫入（`profiles.py`）、獨立檢查點（`run_checkpoints.py`）、Windows `msvcrt`／POSIX `cbreak` QTE 輸入與作用域亂數 |
| `roguelike/ui/` | Rich 終端介面、探索驅動器、職業／背包展示、Meta 商店與事件文字渲染 |
| `main.py` / `windows_entry.py` | CLI 組合根入口與 Windows 可攜版入口（預設將存檔寫於 EXE 旁 `saves/`） |
| `scripts/` | Windows PyInstaller 打包腳本（`build_windows.ps1`）與無 Python PATH 冒煙測試（`smoke_windows.py`） |
| `tests/` | 90 項自動化回歸／整合／隔離測試，以及互動手動驗證腳本（`tests/manual_combat.py`） |

`ExplorationEngine` 採用 Python generator 協程設計（透過 `next()` 與 `.send()` 交換 `Notice`、`RouteChoice`、`Choice`、`Pause`、`UpgradeChoice`、`BattleRequest`、`RoomResolved`、`FloorChoice` 與 `BattleEvent`），`BattleEngine` 則以純 `Action` 與 `BattleEvent` 驅動戰鬥，兩者共用同一組 `random.Random(seed)` 來源。詳細介面契約請見 [docs/PROJECT_GUIDE.md](docs/PROJECT_GUIDE.md)。

## 開發、測試與 Windows 打包

執行完整自動化測試（目前共 90 項單元與整合測試）、位元組碼語法檢查及互動手動驗證：

```powershell
python -X utf8 -m unittest discover -s tests -q
python -m compileall -q -l .
python -m compileall -q roguelike tests scripts
python -X utf8 tests/manual_combat.py full
```

在 Windows 建置獨立可攜版 EXE（需先安裝 `requirements-build.txt` 中的 `pyinstaller==6.22.3`）：

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
powershell -ExecutionPolicy Bypass -File scripts/build_windows.ps1
```

建置產物 `CoolRoguelike.exe`、`cool-roguelike-windows-x64.zip` 與 `SHA256SUMS.txt` 會輸出至 `artifacts/windows/`（不納入 Git 追蹤）。由於本遊戲為互動式主控台應用，建置時須保留 `--console`。

## 常見問題（FAQ）

<details>
<summary>Windows 執行 <code>CoolRoguelike.exe</code> 時出現「未知的發行者」提示怎麼辦？</summary>

可攜版為未經商業程式碼簽章的個人開源建置，Windows SmartScreen 可能會顯示警告。你可比對 GitHub Releases 隨附的 `SHA256SUMS.txt`，或改以原始碼搭配本機 Python 執行。
</details>

<details>
<summary>為什麼在 IDE 內建輸出窗或重導向 stdin 執行時 QTE 會報錯？</summary>

QTE 即時輸入後端需要真正的互動式終端（TTY）以偵測單鍵輸入與精準計時；當偵測到非互動 stdin 時會主動快速報錯而非無限卡住。請使用 Windows Terminal、PowerShell 或標準命令提示字元執行。
</details>

<details>
<summary>使用相同的 <code>--seed</code> 一定會跑出完全一樣的局嗎？</summary>

遊戲內所有路線、事件、商店、敵人、裝備詞綴、掉落與 QTE 物理參數皆共用同一個 `random.Random(seed)`。只要使用相同種子、相同路線與選項決策，並取得相同的 QTE 判定結果即可確定性重播；實際按鍵時機不同則會影響戰鬥與後續結果。
</details>

<details>
<summary>如何中途暫存離開，又與按 <code>Q</code> 撤退有什麼不同？</summary>

在選路畫面或樓層休息處按 `S` 會將目前狀態、角色與亂數狀態完整寫入 `saves/run_<slot>.json` 檢查點，不觸發結算，下次以同一存檔槽啟動即可接續；按 `Q` 則是結束本次遠征並立即結算靈魂碎片與統計進度（同時清除檢查點）。
</details>

<details>
<summary>macOS 或 Linux 能否遊玩？</summary>

程式碼本身使用 Python 3.10+ 與跨平台 `rich`，並實作了 POSIX `cbreak/select` 的 QTE 輸入後端，可用 `.venv/bin/python main.py` 執行；但目前僅於 Windows 10／11 完成實機全流程驗證，POSIX 終端尚未經實機測試。
</details>

<details>
<summary>更新 Windows 可攜版時，如何保留先前的存檔進度？</summary>

請勿直接從 ZIP 壓縮檔內執行，也不要覆蓋或刪除原本 `CoolRoguelike.exe` 旁的 `saves/` 資料夾。更新時將新版本解壓後，保留或複製原本的 `saves/` 資料夾至新執行檔同層目錄即可相容載入。
</details>

## 延伸閱讀與開發文件

- [Windows 可攜版使用說明（docs/WINDOWS_README.txt）](docs/WINDOWS_README.txt)
- [完整架構契約與開發指引（docs/PROJECT_GUIDE.md）](docs/PROJECT_GUIDE.md)
- [貢獻與程式規範（AGENTS.md）](AGENTS.md)
- [Agent 交接規劃提示詞（docs/AGENT_HANDOFF.md）](docs/AGENT_HANDOFF.md)

## 授權條款

本專案採用 [MIT License](LICENSE) 授權發布。
