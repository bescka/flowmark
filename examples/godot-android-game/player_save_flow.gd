extends Node


func load_player_save(slot_id: String) -> Dictionary:
	if slot_id == "empty":
		return {}
	return {"slot_id": slot_id, "level": 3}


func restore_player_state(save: Dictionary) -> Dictionary:
	return {
		"slot_id": save.get("slot_id", ""),
		"level": int(save.get("level", 1)),
		"ready": true,
	}


func start_android_session(slot_id: String) -> Dictionary:
	Flowmark.flow("start Android game session", {"level": "core", "tags": ["gameplay"]})
	var save = Flowmark.step("loads player save", "load_player_save", load_player_save.bind(slot_id), {"level": "support", "tags": ["persistence"]}).call()

	if Flowmark.branch("has no saved game", save.is_empty(), {"level": "core"}):
		return {"ready": false, "reason": "new_game"}

	return Flowmark.step("restores player state", "restore_player_state", restore_player_state.bind(save), {"level": "core"}).call()
