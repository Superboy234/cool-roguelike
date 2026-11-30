"""Compatibility API for legacy callers; new code imports the owning layer."""
from roguelike.domain.progression import (
    AchievementData, AchievementKey, JobType, PermanentUpgrades,
    PlayerStats, Profile, RelicData, RunResult,
)
from roguelike.domain.shop import SHOP_CATALOG, ShopItem, make_relic_item
from roguelike.infrastructure.profiles import ProfileManager

_global_profile_manager = ProfileManager()


def load_profile() -> Profile:
    return _global_profile_manager.load()


def save_profile(profile: Profile) -> None:
    _global_profile_manager.save(profile)


def update_profile_after_run(profile: Profile, result: RunResult) -> list[AchievementKey]:
    return profile.process_run_result(result)


def open_meta_shop(profile: Profile) -> None:
    from roguelike.ui.meta_shop import open_meta_shop as open_shop

    open_shop(profile)


def __getattr__(name: str):
    # Preserve the old class import without loading Rich for model-only callers.
    if name == "MetaShop":
        from roguelike.ui.meta_shop import MetaShop

        return MetaShop
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
