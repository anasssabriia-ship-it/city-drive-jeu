extends Node3D

@export var clay_material: StandardMaterial3D
@onready var view_camera: Camera3D = $Camera3D
var target := Vector3(6.0, 3.6, -3.6)
var yaw := deg_to_rad(27.0)
var pitch := deg_to_rad(13.0)
var distance := 26.0
var clay_enabled := false


func _ready() -> void:
    update_camera()


func update_camera() -> void:
    view_camera.position = target + Vector3(
        sin(yaw) * cos(pitch), sin(pitch), cos(yaw) * cos(pitch)) * distance
    view_camera.look_at(target, Vector3.UP)


func _unhandled_input(event: InputEvent) -> void:
    if event is InputEventMouseMotion and event.button_mask & MOUSE_BUTTON_MASK_LEFT:
        yaw -= event.relative.x * 0.006
        pitch = clampf(pitch + event.relative.y * 0.006, -0.15, 1.45)
    elif event is InputEventMouseButton and event.pressed:
        if event.button_index == MOUSE_BUTTON_WHEEL_UP:
            distance = maxf(2.0, distance * 0.9)
        elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
            distance = minf(70.0, distance * 1.1)
    elif event is InputEventKey and event.pressed and not event.echo:
        match event.keycode:
            KEY_1:
                target = Vector3(6.0, 3.6, -3.6)
                yaw = deg_to_rad(27.0)
                pitch = deg_to_rad(13.0)
                distance = 26.0
            KEY_2:
                target = Vector3(6.0, 3.0, -3.6)
                yaw = deg_to_rad(38.0)
                pitch = deg_to_rad(42.0)
                distance = 27.0
            KEY_3:
                target = Vector3(6.0, 3.0, -4.0)
                yaw = deg_to_rad(215.0)
                pitch = deg_to_rad(24.0)
                distance = 27.0
            KEY_4:
                target = Vector3(9.3, 2.4, -0.3)
                yaw = deg_to_rad(33.0)
                pitch = deg_to_rad(15.0)
                distance = 10.0
            KEY_M:
                clay_enabled = not clay_enabled
                for node in $Commissariat.find_children("*", "MeshInstance3D", true, false):
                    node.material_override = clay_material if clay_enabled else null
    update_camera()
