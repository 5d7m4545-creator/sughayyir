class_name Player
extends CharacterBody3D
## Shared API that enemies, props and the camera use, so they work with any hero
## (the paper hero «صُغير», and the old slime kept for the legacy chapter scene).

signal died

var size := 1.0                       # visual scale factor (1 = normal)
var mode := "normal"                  # normal / climb / hang / ledge / ball / flat / rail / locked …
var cam_yaw := 0.0                    # written by CamRig
var yaw_override := NAN               # chase sections: fixed control direction
var plane_lock := Vector3.ZERO        # side-view sections: movement locked to a plane
var plane_origin := Vector3.ZERO
var face := Vector3.FORWARD
var checkpoint_pos := Vector3.ZERO
var external_force := Vector3.ZERO    # wind, boss inhale…
var dark := 0.0
var invuln := 0.0
var shot_parent: Node

## Radius of the body for touch-range checks (world units).
func body_radius() -> float: return 0.4 * size

func take_hit(_amount: float, _from: Vector3, _knock := 7.0) -> void: pass
func set_expression(_e: String, _hold := 0.0) -> void: pass
func ride_rail(_p: Path3D, _speed := 11.0) -> void: pass
func grow(_amount: float) -> void: pass
func heal_quarters(_q: int) -> void: pass
