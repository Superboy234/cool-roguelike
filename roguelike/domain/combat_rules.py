"""Pure combat arithmetic. Random rolls and effective stats are supplied by callers."""
from dataclasses import dataclass

ATK_MULT = {"perfect": 1.40, "great": 1.05, "good": 0.80, "miss": 0.00}
CHARGE_MULT = {"perfect": 1.30, "great": 1.05, "good": 0.85, "miss": 0.00}
MASH_MULT = {"S": 1.25, "A": 1.05, "B": 0.90, "C": 0.75, "D": 0.50}
DEF_MULT_PARRY = {"perfect": -0.25, "great": -0.10, "good": 0.60, "miss": 1.00}
DEF_MULT_SINGLE = {"perfect": -0.15, "great": -0.05, "good": 0.70, "miss": 1.00}
LUCK_COMBAT_CAP = 3.0


def dodge_chance(evasion: float, luck: float) -> float:
    return max(0.0, min(0.45, evasion + max(0.0, min(luck, LUCK_COMBAT_CAP)) * 0.004))


def lucky_hit_chance(rate: float, luck: float) -> float:
    return max(0.0, min(0.35, rate + max(0.0, min(luck, LUCK_COMBAT_CAP)) * 0.004))


def base_damage(attack: int, defense: int) -> int:
    return max(1, attack - defense)


def skill_base_damage(attack: float, defense: float, power: float, flat: float,
                      variance: int, penetration: float, execute: bool = False) -> float:
    raw = int(attack * power) + flat + variance
    if execute:
        raw = int(raw * 2.5)
    return base_damage(raw, int(defense * (1.0 - penetration)))


@dataclass(frozen=True)
class DamageResult:
    damage: int
    critical: bool
    lucky: bool


def resolve_damage(base: float, action_mult: float, element_mult: float,
                   crit_rate: float, crit_mult: float, lucky_rate: float,
                   crit_roll: float, lucky_roll: float) -> DamageResult:
    # Preserve truncation after each multiplier, rather than rounding at the end.
    damage = int(base * action_mult * element_mult)
    critical = damage > 0 and crit_roll < crit_rate
    lucky = damage > 0 and lucky_roll < lucky_rate
    if critical:
        damage = int(damage * crit_mult)
    if lucky:
        damage = int(damage * 1.3)
    return DamageResult(max(0, damage), critical, lucky)


def incoming_damage(attack: int, defense: int, variance: int, element_mult: float = 1.0,
                    defending: bool = False, magic: bool = False) -> int:
    effective_defense = int(defense * 0.3) if magic else defense
    damage = int(max(3 if magic else 1, attack + variance - effective_defense) * element_mult)
    if defending:
        damage = max(1, int(damage * 0.7) if magic else damage // 2)
    return damage


def escape_chance(speed: float, enemy_speed: float) -> float:
    return max(0.15, min(0.9, 0.4 + 0.2 * (speed - enemy_speed) / (speed + enemy_speed + 0.1)))


def tick_cooldowns(cooldowns: dict[str, int]) -> dict[str, int]:
    return {name: max(0, remaining - 1) for name, remaining in cooldowns.items()}


@dataclass(frozen=True)
class SurvivalResult:
    hp: int
    consumed_feather: bool = False
    miracle: bool = False


def resolve_survival(hp: int, max_hp: int, feathers: int, survive_lethal: bool,
                     roll: float = 1.0) -> SurvivalResult:
    if hp > 0:
        return SurvivalResult(hp)
    if feathers > 0:
        return SurvivalResult(max(1, int(max_hp * 0.5)), consumed_feather=True)
    if survive_lethal and roll < 0.5:
        return SurvivalResult(1, miracle=True)
    return SurvivalResult(0)
