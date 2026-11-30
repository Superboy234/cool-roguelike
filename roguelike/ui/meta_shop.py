"""Terminal presentation for the permanent-upgrade shop."""
from __future__ import annotations

import time
from rich.console import Console
from rich.panel import Panel
from rich import box
from roguelike.domain.progression import Profile
from roguelike.domain.shop import SHOP_CATALOG

console = Console()

class MetaShop:
    def __init__(self, profile: Profile):
        self.profile = profile

    def render_header(self):
        # 移除 Table Grid，改用純文字排版，避免小螢幕折行問題
        stats_text = (
            f"[green]MaxHP +{self.profile.upgrades.max_hp}[/green] | "
            f"[red]ATK +{self.profile.upgrades.atk}[/red] | "
            f"[blue]DEF +{self.profile.upgrades.defense}[/blue] | "
            f"[yellow]天賦選項: {self.profile.upgrades.talent_choices}[/yellow]"
        )

        header_content = (
            f"[bold cyan]擁有的靈魂碎片:[/bold cyan] [bold magenta]{self.profile.soul} ✦[/bold magenta]\n"
            f"[bold]永久屬性:[/bold] {stats_text}\n"
            f"[bold]持有遺物:[/bold] [purple]{self.profile.meta_relics}[/purple]\n"
            f"[bold]已解鎖職業:[/bold] [cyan]{', '.join([j.value for j in self.profile.unlocked_jobs])}[/cyan]"
        )

        panel = Panel(header_content, title="[bold yellow]✨ Meta 商店：靈魂交換所 ✨[/bold yellow]", border_style="yellow", box=box.ROUNDED)
        console.print(panel)

    def open(self):
        while True:
            console.clear()
            self.render_header()
            
            available_items = [item for item in SHOP_CATALOG if item.can_buy(self.profile, item)]
            
            if not available_items:
                console.print("\n[dim]你已經買光這裡能提供的一切了。[/dim]")
                input("\n按 Enter 離開...")
                return

            # 使用純文字列表取代原本的 Rich Table
            console.print("\n[bold yellow]--- 商品列表 ---[/bold yellow]")
            affordable_count = 0
            
            for idx, item in enumerate(available_items, start=1):
                cost = item.cost_calc(self.profile, item)
                
                # 根據是否買得起決定顯示顏色
                if self.profile.soul < cost:
                    cost_str = f"[dim red]({cost} ✦)[/dim red]"
                    name_str = f"[dim]{item.name}[/dim]"
                else:
                    cost_str = f"[bold magenta]({cost} ✦)[/bold magenta]"
                    name_str = f"[bold white]{item.name}[/bold white]"
                    affordable_count += 1
                
                # 印出格式化的一行商品資訊，並將說明放在第二行縮排
                console.print(f"[cyan]{idx:2d}.[/cyan] {name_str} {cost_str}")
                console.print(f"    [dim]{item.desc}[/dim]")

            if affordable_count == 0:
                console.print("\n[dim red]你手上的靈魂碎片不足以購買任何東西。[/dim red]")
            
            console.print("\n  [bold]0.[/bold] 離開 Meta 商店")
            cmd = input("\n> 選擇要購買的編號（0 離開）：").strip()
            
            if cmd == "0":
                console.print("[dim]你離開了 Meta 商店。[/dim]")
                break
                
            if not cmd.isdigit() or int(cmd) < 1 or int(cmd) > len(available_items):
                console.print("[red]無效的選擇！[/red]")
                time.sleep(1)
                continue

            selected_item = available_items[int(cmd) - 1]
            cost = selected_item.cost_calc(self.profile, selected_item)
            
            if self.profile.soul < cost:
                console.print("[red]靈魂碎片不足！[/red]")
                time.sleep(1)
                continue

            unlocked_before = {
                key for key, data in self.profile.achievements.items() if data.unlocked
            }
            self.profile.soul -= cost
            selected_item.apply_effect(self.profile)
            newly_unlocked = [
                key
                for key, data in self.profile.achievements.items()
                if data.unlocked and key not in unlocked_before
            ]
            console.print(f"\n[bold green]成功購買：{selected_item.name}！[/bold green]")
            for ach_key in newly_unlocked:
                console.print(f"[bold yellow]解鎖成就：{ach_key.title}[/bold yellow]")
            time.sleep(1.5)

def open_meta_shop(profile: Profile) -> None:
    shop = MetaShop(profile)
    shop.open()

