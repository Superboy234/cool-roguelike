深淵遠征 — Windows x64 可攜版

下載 ZIP 並解壓到可寫入的資料夾，雙擊 CoolRoguelike.exe 即可開始。
也可單獨下載 EXE。程式已包含 Python 與相依套件，不需要另裝 Python。
建議使用 Windows 10/11 x64，或從 Windows Terminal / PowerShell 啟動。

預設存檔位於 EXE 旁的 saves 資料夾。更新版本時保留此資料夾。
不要直接從 ZIP 內執行，也不要放在無寫入權限的系統目錄。

選路：數字 / Enter；M 角色、素材與套裝（M 內按 I 可比較、E 換裝、D 分解得鍛造素材）、P 藥水、H 紀錄、S 暫存離開、? 說明、Q 撤退結算。
營火與商店：營火可選 3 消耗素材鍛造已裝備武器／護甲／飾品（最高 +5）；商店按 S 可變賣背包裝備（0 金幣帶裝備亦可進店變賣）。
戰鬥：A 攻擊、S 技能、D 防禦、H 藥水、I 分析、R 逃跑（武器元素可觸發屬性相剋）。
QTE：抓準時機按 Enter。部分敵人不可逃跑。

命令列範例：
  .\CoolRoguelike.exe --slot demo --seed 42
  .\CoolRoguelike.exe --save-dir D:\Games\RoguelikeSaves
  .\CoolRoguelike.exe --help

雙擊啟動時，結束畫面會保留至按 Enter 關閉。
在選路或層間可按 S 暫存檢查點（saves\run_<slot>.json），下次啟動同一存檔槽即可繼續；撤退、陣亡或通關結算後才會寫入永久進度並清除暫存檔。

這是未經程式碼簽章的個人專案版本；Windows 可能顯示未知發行者提示。
下載來源：https://github.com/Superboy234/cool-roguelike/releases
