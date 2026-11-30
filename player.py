"""Legacy interactive character adapter. Headless clients use domain.player.Player."""
from roguelike.domain.player import Player as PlayerData


class Player(PlayerData):
    def equip(self, equipment):
        from roguelike.ui.player import equipment_changed
        super().equip(equipment)
        equipment_changed(equipment)

    def consider_new_equipment(self, equipment):
        super().consider_new_equipment(equipment)

    def gain_exp(self, amount, choose=None, rng=None):
        from roguelike.ui.player import choose_upgrade, render_exp_bar
        super().gain_exp(amount, choose if choose is not None else choose_upgrade, rng)
        render_exp_bar(self)

    def add_skill(self, skill):
        from roguelike.ui.player import skill_learned
        known = skill in self.skills
        super().add_skill(skill)
        if not known:
            skill_learned(skill)

    def use_potion(self):
        from roguelike.ui.player import potion_used
        healed = super().use_potion()
        potion_used(self, healed)
        return healed

    def open_inventory_menu(self):
        from roguelike.ui.player import open_inventory_menu
        open_inventory_menu(self)
