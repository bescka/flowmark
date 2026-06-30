# Flowmark Godot Addon

Runtime-safe GDScript marker helpers for Flowmark.

Copy `addons/flowmark/Flowmark.gd` into a Godot project, then call the static helpers from normal scripts:

```gdscript
func load_match_state(slot_id: String) -> Dictionary:
	Flowmark.flow("load match state", {"level": "core", "tags": ["gameplay"]})
	var save = Flowmark.step("loads save slot", "load_save_slot", load_save_slot.bind(slot_id), {"level": "support"}).call()

	if Flowmark.branch("has no save slot", save.is_empty(), {"level": "core"}):
		return {}

	return Flowmark.step("normalizes match state", "normalize_match_state", normalize_match_state.bind(save)).call()
```

The helpers are small pass-throughs and avoid editor-only APIs, so they can remain in exported Android builds. Static graph extraction runs from the Flowmark CLI during development or CI.

Metadata is optional in relaxed mode. Add it when you want cleaner graph filtering, outline views, or stricter project checks.
