extends Node3D
# Smoke test of the actual GOAT dependency only; replace this scene during production.
func _ready():
	await get_tree().process_frame
	assert($Player.camera is Camera3D)
	assert(InputMap.has_action("goat_move_player_forward"))
	assert(get_node("/root/goat").game_mode == get_node("/root/goat").GameMode.EXPLORING)
	$Player.get_node("Scope").hide()
	print("INCISO_GOAT_BASE_OK")
