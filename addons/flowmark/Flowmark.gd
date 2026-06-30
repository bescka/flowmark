class_name Flowmark
extends RefCounted

## Runtime-safe marker helpers for Godot projects.
##
## These helpers intentionally avoid editor-only APIs so they can be present in
## exported games, including Android builds. Graph extraction happens outside
## the game through the Flowmark CLI.

static func flow(_label: String, _metadata: Dictionary = {}) -> void:
	pass


static func step(_label: String, _target: String, callable: Callable, _metadata: Dictionary = {}) -> Callable:
	return callable


static func branch(_label: String, condition: Variant, _metadata: Dictionary = {}) -> bool:
	return bool(condition)


static func loop(_label: String, iterable: Variant, _metadata: Dictionary = {}) -> Variant:
	return iterable
