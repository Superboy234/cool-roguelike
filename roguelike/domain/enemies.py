from __future__ import annotations
from dataclasses import dataclass
import random
from typing import Literal
Element = Literal['physical', 'fire', 'ice', 'poison', 'holy', 'shadow']

@dataclass
class Enemy:
    name: str
    max_hp: int
    hp: int
    atk: int
    defense: int
    kind: str = 'normal'
    behavior: str = 'normal'
    element: Element = 'physical'
    speed: int = 10
    evasion: float = 0.03
    luck: float = 0.0

    def is_alive(self) -> bool:
        return self.hp > 0

def _roll_element(kind: str, rng=None) -> Element:
    rng = rng if rng is not None else random
    if kind == 'boss':
        pool = ['fire', 'ice', 'poison', 'holy', 'shadow']
        return rng.choice(pool)
    if kind == 'elite':
        pool = ['physical', 'fire', 'ice', 'poison', 'shadow']
        return rng.choice(pool)
    pool = ['physical', 'physical', 'poison', 'fire', 'ice']
    return rng.choice(pool)

def create_enemy(floor: int, kind: str='normal', *, rng=None) -> Enemy:
    rng = rng if rng is not None else random
    base_hp = 22 + floor * 6
    base_atk = 8 + floor * 3
    base_def = 1 + floor
    if kind == 'elite':
        base_hp = int(base_hp * 1.7)
        base_atk = int(base_atk * 1.6)
        base_def = int(base_def * 1.4)
    elif kind == 'boss':
        base_hp = int(base_hp * 2.7)
        base_atk = int(base_atk * 2.0)
        base_def = int(base_def * 1.8)
    hp = base_hp + rng.randint(-5, 8)
    atk = base_atk + rng.randint(-2, 3)
    dfn = base_def + rng.randint(0, 2)
    hp = max(hp, 10)
    atk = max(atk, 4)
    dfn = max(dfn, 0)
    if kind == 'boss':
        names = ['深淵守望者', '扭曲之王', '遠古遺靈', '百層魔王的先鋒', '腐敗樹心', '墮落城主', '霧谷監察者', '黑塔守門人', '失落王庭的看守', '潮汐巨像', '地底王座的守衛', '熔岩監工', '冰封領主', '風暴審判者', '荒原號角者']
    elif kind == 'elite':
        names = ['狂怒戰士', '黑曜石魔像', '地城督軍', '荒野領主', '鐵甲禁衛', '風暴斥候', '血紋狂信徒', '失落騎兵', '暗巷劊子手', '符文守衛', '疫病祭司', '深洞督察官', '石牙隊長', '灰燼刺客', '冷焰術士', '枯木遊俠']
    else:
        names = ['史萊姆群', '骷髏弓手', '洞窟巨鼠', '腐蝕史萊姆', '暗影盜賊', '石甲蟲', '失控法師學徒', '洞穴蝙蝠', '野狼斥候', '毒牙蛇', '流浪強盜', '地城小混混', '散落骷髏', '迷路哥布林', '破布僵屍', '沉睡石像鬼', '盜墓小偷', '洞窟蠍子', '枯骨槍兵', '腐沼魚人', '潮濕泥怪', '迷霧幽靈', '森林野豬', '失控傭兵', '廢棄守衛人偶', '地底螢火蟲群', '爛泥殭屍狗', '洞穴水蛭', '砂砾蜥蜴']
    name = rng.choice(names)
    if kind == 'boss':
        behaviors = ['berserk', 'poison', 'caster']
        weights = [3, 3, 4]
    elif kind == 'elite':
        behaviors = ['normal', 'berserk', 'poison', 'caster']
        weights = [2, 3, 3, 3]
    else:
        behaviors = ['normal', 'berserk', 'poison', 'caster']
        weights = [4, 2, 2, 2]
    behavior = rng.choices(behaviors, weights=weights, k=1)[0]
    speed_base = 8 + floor * 2
    if kind == 'elite':
        speed_base += 4
    elif kind == 'boss':
        speed_base += 8
    speed = max(6, speed_base + rng.randint(-3, 3))
    evasion = min(0.35, 0.03 + speed * 0.003 + (0.02 if kind != 'normal' else 0.0))
    luck = 0.05 if kind != 'normal' else 0.02
    elem = _roll_element(kind, rng=rng)
    return Enemy(name=name, max_hp=hp, hp=hp, atk=atk, defense=dfn, kind=kind, behavior=behavior, element=elem, speed=speed, evasion=evasion, luck=luck)
