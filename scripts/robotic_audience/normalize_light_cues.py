"""Repair stale Bezier handles without changing the approved raised-pose light."""
import bpy
HIGH = 159.08905029296875  # Measured energy in the approved frame-125 render.
LOW = HIGH / 1.35
light = bpy.data.objects['LIGHT_FRONT_WHITE'].data
for layer in light.animation_data.action.layers:
    for strip in layer.strips:
        for bag in strip.channelbags:
            for fc in bag.fcurves:
                if fc.data_path != 'energy':
                    continue
                for k in fc.keyframe_points:
                    k.co.y = HIGH if 65 <= k.co.x <= 225 else LOW
                    k.handle_left_type = 'AUTO_CLAMPED'
                    k.handle_right_type = 'AUTO_CLAMPED'
                fc.update()
light['NORMAL_WATTS'] = LOW
light['SHOUT_WATTS'] = HIGH
light['SHOUT_MULTIPLIER'] = 1.35
result = {'normal_watts': LOW, 'shout_watts': HIGH, 'shout_multiplier': 1.35}
