"""Unreal รันไฟล์นี้อัตโนมัติเมื่อเปิดโปรเจกต์: ถ้ายังไม่ได้ import asset จะเริ่มติดตั้งให้เอง"""
import unreal
import ava_setup

_state = {"handle": None, "wait": 0}


def _tick(_dt):
    _state["wait"] += 1
    if _state["wait"] < 30 or unreal.AssetRegistryHelpers.get_asset_registry().is_loading_assets():
        return
    unreal.unregister_slate_post_tick_callback(_state["handle"])
    if ava_setup.needs_setup():
        ava_setup.run()
    else:
        unreal.log("[AVA] assets พร้อมแล้ว กด Play ได้เลย")


if not unreal.SystemLibrary.is_running_commandlet() if hasattr(unreal.SystemLibrary, "is_running_commandlet") else True:
    _state["handle"] = unreal.register_slate_post_tick_callback(_tick)
