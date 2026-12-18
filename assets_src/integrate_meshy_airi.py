"""
Proyecto Zelo - Importa el modelo Airi de Meshy AI desde Descargas,
lo decima a estilo Low Poly (~3,500 tris), elimina el pedestal,
asigna Vertex Colors (COLOR_0) por zona anatomica, aplica Rig Humanoid,
5 animaciones 60 FPS sentada en el cuarto y exporta airi_study_room_mobile.glb.
"""

import os
import sys
import bpy
import bmesh
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import build_airi_study_room as room_gen

MESHY_GLB = "/home/kineyo/Downloads/Airi Character Sprite Sheet_Meshy_AI_2026-12-18_a200f3.glb"
OUTPUT_GLB = room_gen.OUTPUT_GLB
PREVIEW_PNG = os.path.join(SCRIPT_DIR, "meshy_airi_preview.png")


def paint_airi_lowpoly_colors(airi_obj):
    """Elimina la base circular inferior y asigna colores Low-Poly (COLOR_0) por zona."""
    mesh = airi_obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)

    # 1. Eliminar vertices de la base/pedestal circular inferior (z < 0.045 y lejos de los pies)
    to_del = [v for v in bm.verts if v.co.z < 0.042 and (abs(v.co.x) > 0.14 or v.co.y > 0.08 or v.co.y < -0.14)]
    if to_del:
        bmesh.ops.delete(bm, geom=to_del, context="VERTS")

    color_layer = bm.loops.layers.color.new("Col")

    C_SKIN    = (0.96, 0.82, 0.73, 1.0)
    C_HAIR    = (0.46, 0.27, 0.17, 1.0)
    C_CLIP    = (0.96, 0.85, 0.52, 1.0)
    C_GLASSES = (0.16, 0.13, 0.13, 1.0)
    C_SWEATER = (0.94, 0.89, 0.77, 1.0)
    C_SHIRT   = (0.98, 0.98, 0.99, 1.0)
    C_SKIRT   = (0.16, 0.21, 0.32, 1.0)
    C_SOCKS   = (0.96, 0.96, 0.97, 1.0)
    C_SHOES   = (0.29, 0.18, 0.13, 1.0)

    for f in bm.faces:
        f.smooth = False
        c = f.calc_center_median()
        x, y, z = c.x, c.y, c.z
        col = C_SWEATER

        if z >= 1.29:
            # Cabeza / cabello / rostro / lentes
            if y < -0.055 and abs(x) < 0.068 and 1.29 <= z <= 1.43:
                if 1.375 <= z <= 1.415 and (0.012 < abs(x) < 0.055) and y < -0.095:
                    col = C_GLASSES
                else:
                    col = C_SKIN
            elif x < -0.075 and -0.06 <= y <= 0.02 and 1.44 <= z <= 1.52:
                col = C_CLIP
            else:
                col = C_HAIR
        elif z >= 1.23:
            # Cuello / camisa blanca
            if abs(x) < 0.058 and abs(y) < 0.058:
                col = C_SKIN if z >= 1.265 else C_SHIRT
            else:
                col = C_SWEATER
        elif z >= 0.84:
            # Sueter crema (torso y mangas)
            col = C_SWEATER
        elif z >= 0.72 and abs(x) > 0.19:
            # Manos en A-pose
            col = C_SKIN
        elif z >= 0.60:
            # Falda plisada azul marino
            col = C_SKIRT
        elif z >= 0.22:
            # Piernas
            col = C_SKIN
        elif z >= 0.09:
            # Calcetas blancas
            col = C_SOCKS
        else:
            # Mocasines cafes
            col = C_SHOES

        for loop in f.loops:
            loop[color_layer] = col

    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def import_and_decimate_meshy_airi(target_tris=None):
    bpy.ops.import_scene.gltf(filepath=MESHY_GLB)
    imported_meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    assert imported_meshes, "No se encontro ninguna malla en el GLB de Meshy"

    bpy.ops.object.select_all(action="DESELECT")
    for o in imported_meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = imported_meshes[0]
    if len(imported_meshes) > 1:
        bpy.ops.object.join()

    airi_obj = bpy.context.view_layer.objects.active
    airi_obj.name = "Airi_Mesh"
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    coords = [v.co for v in airi_obj.data.vertices]
    min_z = min(c.z for c in coords)
    max_z = max(c.z for c in coords)
    scale_factor = 1.58 / max(max_z - min_z, 0.01)

    for v in airi_obj.data.vertices:
        v.co.z -= min_z
        v.co *= scale_factor
    airi_obj.data.update()

    orig_tris = sum(len(p.vertices) - 2 for p in airi_obj.data.polygons)
    print(f"MESHY_ORIG_TRIS={orig_tris}")
    if target_tris is not None and orig_tris > target_tris:
        dec = airi_obj.modifiers.new(name="LowPolyDecimate", type="DECIMATE")
        dec.decimate_type = "COLLAPSE"
        dec.ratio = max(0.005, min(1.0, target_tris / float(orig_tris)))
        dec.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=dec.name)

    paint_airi_lowpoly_colors(airi_obj)

    mat_vc = bpy.data.materials.new("Mat_Airi_VertexColor")
    mat_vc.use_nodes = True
    nt = mat_vc.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.85
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.12

    vc_node = nt.nodes.new("ShaderNodeVertexColor")
    vc_node.layer_name = "Col"
    nt.links.new(vc_node.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    airi_obj.data.materials.clear()
    airi_obj.data.materials.append(mat_vc)

    final_tris = sum(len(p.vertices) - 2 for p in airi_obj.data.polygons)
    print(f"MESHY_LOWPOLY_TRIS={final_tris}")
    return airi_obj


def create_humanoid_armature():
    arm_data = bpy.data.armatures.new("Airi_Armature_Data")
    arm_obj = bpy.data.objects.new("Airi_Armature", arm_data)
    bpy.context.scene.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def make_bone(name, head, tail, parent=None, connect=False):
        b = eb.new(name)
        b.head = Vector(head)
        b.tail = Vector(tail)
        if parent:
            b.parent = parent
            b.use_connect = connect
        return b

    b_root = make_bone("Root", (0, 0, 0), (0, -0.15, 0))
    b_hips = make_bone("Hips", (0, 0, 0.82), (0, 0, 0.92), b_root)
    b_spine = make_bone("Spine", (0, 0, 0.92), (0, 0, 1.06), b_hips, True)
    b_chest = make_bone("Chest", (0, 0, 1.06), (0, 0, 1.25), b_spine, True)
    b_neck = make_bone("Neck", (0, 0, 1.25), (0, 0, 1.32), b_chest, True)
    b_head = make_bone("Head", (0, 0, 1.32), (0, 0, 1.56), b_neck, True)

    for side, sx in [("L", 1.0), ("R", -1.0)]:
        sh = make_bone(f"Shoulder.{side}", (sx * 0.04, 0, 1.22), (sx * 0.14, 0, 1.22), b_chest)
        ua = make_bone(f"UpperArm.{side}", (sx * 0.14, 0, 1.22), (sx * 0.25, 0, 1.02), sh, True)
        fa = make_bone(f"Forearm.{side}", (sx * 0.25, 0, 1.02), (sx * 0.34, 0, 0.82), ua, True)
        ha = make_bone(f"Hand.{side}", (sx * 0.34, 0, 0.82), (sx * 0.39, 0, 0.74), fa, True)
        make_bone(f"Fingers.{side}", (sx * 0.39, 0, 0.74), (sx * 0.42, 0, 0.69), ha, True)

    for side, sx in [("L", 1.0), ("R", -1.0)]:
        ul = make_bone(f"UpLeg.{side}", (sx * 0.085, 0, 0.82), (sx * 0.085, 0, 0.45), b_hips)
        lg = make_bone(f"Leg.{side}", (sx * 0.085, 0, 0.45), (sx * 0.085, 0, 0.08), ul, True)
        ft = make_bone(f"Foot.{side}", (sx * 0.085, 0, 0.08), (sx * 0.085, -0.10, 0.02), lg, True)
        make_bone(f"Toe.{side}", (sx * 0.085, -0.10, 0.02), (sx * 0.085, -0.16, 0.02), ft, True)

    bpy.ops.object.mode_set(mode="OBJECT")
    return arm_obj


def main():
    room_gen.clear_scene()
    airi_obj = import_and_decimate_meshy_airi(target_tris=None)
    arm_obj = create_humanoid_armature()

    bpy.ops.object.select_all(action="DESELECT")
    airi_obj.select_set(True)
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    # Si Bone Heat Weighting fallo silenciosamente (comun en mallas muy densas), usar ARMATURE_ENVELOPE
    if not any(len(v.groups) > 0 for v in airi_obj.data.vertices):
        bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
        bpy.ops.object.parent_set(type="ARMATURE_ENVELOPE")

    mat_atlas, mat_emissive = room_gen.create_atlas_material()
    room_gen.create_room_environment(mat_atlas, mat_emissive)
    room_gen.build_animations(arm_obj)

    # Ajustar ligeramente la altura en todas las acciones para que el sueter quede limpio arriba del escritorio
    for act in bpy.data.actions:
        for fc in act.fcurves:
            if fc.data_path == 'pose.bones["Hips"].location' and fc.array_index == 1:
                for kp in fc.keyframe_points:
                    kp.co.y = -0.26

    total_tris = room_gen.count_tris()
    print(f"TOTAL_SCENE_TRIS={total_tris}")

    os.makedirs(os.path.dirname(OUTPUT_GLB), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=OUTPUT_GLB,
        export_format="GLB",
        export_animations=True,
        export_nla_strips=True,
        export_anim_single_armature=True,
        export_apply=False,
    )
    print(f"EXPORTED_GLB={OUTPUT_GLB}")

    room_gen.PREVIEW_PNG = PREVIEW_PNG
    room_gen.render_preview()
    print(f"RENDERED_PREVIEW={PREVIEW_PNG}")


if __name__ == "__main__":
    main()
