"""
Proyecto Zelo - Generador Blender (bpy) para Airi + Cuarto de Estudio Low-Poly
Usa lofts contorneados anime (sin cilindros/cubos roboticos), postura sentada
detras del escritorio con antebrazos apoyados, lentes huecos, rostro anime 1024x1024,
Rig Humanoid (24 huesos), 5 animaciones a 60 FPS y ciudad al atardecer.
"""

import math
import os
import bpy
import bmesh
from mathutils import Vector, Euler

OUTPUT_GLB = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "app", "src", "main", "assets", "models", "airi_study_room_mobile.glb")
)
PREVIEW_PNG = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "airi_study_room_preview.png")
)

PALETTE = {
    "skin":           (0.97, 0.83, 0.74, 1.0),
    "skin_shadow":    (0.90, 0.71, 0.61, 1.0),
    "hair":           (0.48, 0.29, 0.18, 1.0),
    "hair_dark":      (0.35, 0.20, 0.12, 1.0),
    "hair_light":     (0.60, 0.39, 0.25, 1.0),
    "hair_clip":      (0.96, 0.86, 0.56, 1.0),
    "glasses":        (0.16, 0.13, 0.13, 1.0),
    "sweater":        (0.95, 0.90, 0.78, 1.0),
    "sweater_rib":    (0.88, 0.81, 0.68, 1.0),
    "shirt_white":    (0.98, 0.98, 0.99, 1.0),
    "skirt_navy":     (0.17, 0.22, 0.33, 1.0),
    "socks_white":    (0.96, 0.96, 0.97, 1.0),
    "shoes_brown":    (0.30, 0.19, 0.14, 1.0),
    "wood_desk":      (0.58, 0.40, 0.26, 1.0),
    "wood_dark":      (0.40, 0.26, 0.17, 1.0),
    "chair_orange":   (0.78, 0.43, 0.25, 1.0),
    "room_wall":      (0.82, 0.80, 0.78, 1.0),
    "room_floor":     (0.48, 0.34, 0.24, 1.0),
    "window_frame":   (0.93, 0.92, 0.90, 1.0),
    "book_red":       (0.84, 0.34, 0.28, 1.0),
    "book_blue":      (0.28, 0.48, 0.70, 1.0),
    "book_teal":      (0.22, 0.58, 0.56, 1.0),
    "paper_cream":    (0.98, 0.96, 0.91, 1.0),
    "laptop_silver":  (0.80, 0.82, 0.86, 1.0),
    "mug_white":      (0.96, 0.95, 0.92, 1.0),
    "pencil_yellow":  (0.96, 0.77, 0.22, 1.0),
    "lamp_metal":     (0.25, 0.27, 0.31, 1.0),
    "city_bldg_1":    (0.36, 0.38, 0.52, 1.0),
    "city_bldg_2":    (0.54, 0.45, 0.50, 1.0),
    "city_bldg_3":    (0.70, 0.56, 0.50, 1.0),
    "city_win_dark":  (0.20, 0.22, 0.30, 1.0),
    "city_win_lit":   (0.98, 0.85, 0.48, 1.0),
    "city_road":      (0.28, 0.29, 0.34, 1.0),
    "tree_green":     (0.34, 0.58, 0.34, 1.0),
    "cloud_pink":     (0.94, 0.74, 0.76, 1.0),
    "sky_top":        (0.48, 0.48, 0.74, 1.0),
    "sky_mid":        (0.74, 0.63, 0.78, 1.0),
    "sky_horizon":    (0.98, 0.76, 0.52, 1.0),
}
PALETTE_KEYS = list(PALETTE.keys())


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def set_pixel(pixels, size, x, y, rgba):
    if 0 <= x < size and 0 <= y < size:
        p = (y * size + x) * 4
        pixels[p], pixels[p + 1], pixels[p + 2], pixels[p + 3] = rgba


def draw_disc(pixels, size, cx, cy, r, rgba):
    r2 = r * r
    for dy in range(-int(r) - 1, int(r) + 2):
        for dx in range(-int(r) - 1, int(r) + 2):
            if dx * dx + dy * dy <= r2:
                set_pixel(pixels, size, int(cx + dx), int(cy + dy), rgba)


def draw_ellipse(pixels, size, cx, cy, rx, ry, rgba):
    for dy in range(-int(ry) - 1, int(ry) + 2):
        for dx in range(-int(rx) - 1, int(rx) + 2):
            if (dx / rx) ** 2 + (dy / ry) ** 2 <= 1.0:
                set_pixel(pixels, size, int(cx + dx), int(cy + dy), rgba)


def create_atlas_material():
    size = 1024
    img = bpy.data.images.new("Airi_Palette_Atlas", width=size, height=size, alpha=False)
    pixels = [0.97] * (size * size * 4)

    skin = PALETTE["skin"]
    for y in range(512, 1024):
        row = y * size * 4
        for x in range(512, 1024):
            p = row + x * 4
            pixels[p], pixels[p + 1], pixels[p + 2], pixels[p + 3] = skin

    white = (0.99, 0.99, 1.0, 1.0)
    iris = (0.44, 0.25, 0.14, 1.0)
    iris_light = (0.66, 0.42, 0.24, 1.0)
    pupil = (0.14, 0.08, 0.06, 1.0)
    lash = (0.18, 0.11, 0.08, 1.0)
    blush = (0.96, 0.70, 0.65, 1.0)

    for sx in [-1, 1]:
        ex = 768 + sx * 86
        ey = 795
        draw_ellipse(pixels, size, ex + sx * 10, ey - 66, 36, 14, blush)
        draw_ellipse(pixels, size, ex, ey, 42, 48, white)
        draw_ellipse(pixels, size, ex - sx * 3, ey - 2, 30, 38, iris)
        draw_ellipse(pixels, size, ex - sx * 3, ey - 15, 22, 15, iris_light)
        draw_disc(pixels, size, ex - sx * 3, ey + 2, 15, pupil)
        draw_disc(pixels, size, ex - 12, ey + 19, 10, white)
        draw_disc(pixels, size, ex + 11, ey - 14, 4, white)
        for dx in range(-44, 45):
            arc_y = ey + 40 - int((dx * dx) / 68.0)
            for t in range(-5, 6):
                set_pixel(pixels, size, ex + dx, arc_y + t, lash)
        for dx in range(-32, 33):
            by = ey + 68 - int((dx * dx) / 140.0)
            for t in range(-3, 4):
                set_pixel(pixels, size, ex + dx, by + t, lash)

    draw_disc(pixels, size, 768, 728, 3, (0.78, 0.56, 0.48, 1.0))
    for dx in range(-28, 29):
        my = 684 + int((dx * dx) / 55.0)
        for t in range(-2, 3):
            set_pixel(pixels, size, 768 + dx, my + t, lash)

    cell = 64
    for idx, key in enumerate(PALETTE_KEYS):
        gx = idx % 8
        gy = 15 - (idx // 8)
        col = PALETTE[key]
        for y in range(gy * cell, (gy + 1) * cell):
            row = y * size * 4
            for x in range(gx * cell, (gx + 1) * cell):
                p = row + x * 4
                pixels[p], pixels[p + 1], pixels[p + 2], pixels[p + 3] = col

    img.pixels.foreach_set(pixels)
    img.pack()

    mat = bpy.data.materials.new("Mat_Mobile_Atlas")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.88
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.12
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.interpolation = "Linear"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    mat_em = bpy.data.materials.new("Mat_Mobile_Emissive")
    mat_em.use_nodes = True
    nt2 = mat_em.node_tree
    nt2.nodes.clear()
    out2 = nt2.nodes.new("ShaderNodeOutputMaterial")
    bsdf2 = nt2.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf2.inputs["Base Color"].default_value = (1.0, 0.90, 0.58, 1.0)
    bsdf2.inputs["Emission Color"].default_value = (1.0, 0.84, 0.45, 1.0)
    bsdf2.inputs["Emission Strength"].default_value = 1.4
    nt2.links.new(bsdf2.outputs["BSDF"], out2.inputs["Surface"])

    return mat, mat_em


def get_uv_for_color(color_name):
    idx = PALETTE_KEYS.index(color_name)
    gx = idx % 8
    gy = 15 - (idx // 8)
    return ((gx + 0.5) / 16.0, (gy + 0.5) / 16.0)


def assign_uv_and_vg(bm, uv_layer, verts, uv, vgroup_layer=None, bone_idx=0):
    for v in verts:
        if vgroup_layer is not None:
            v[vgroup_layer][bone_idx] = 1.0
    vset = set(verts)
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.smooth = False
            for loop in f.loops:
                loop[uv_layer].uv = uv


def add_loft(bm, uv_layer, rings, color_name, vgroup_layer=None, bone_weights=None, cap_ends=True):
    """
    Construye una malla organica contorneada conectando anillos de vertices [(x,y,z), ...].
    bone_weights: lista opcional de (bone_idx, weight) por cada anillo.
    """
    n_seg = len(rings[0])
    ring_verts = []
    all_verts = []
    for r_i, ring in enumerate(rings):
        rv = []
        for pt in ring:
            v = bm.verts.new(Vector(pt))
            if vgroup_layer is not None and bone_weights is not None:
                b_i = bone_weights[r_i]
                v[vgroup_layer][b_i] = 1.0
            rv.append(v)
            all_verts.append(v)
        ring_verts.append(rv)

    for r_i in range(len(ring_verts) - 1):
        r0 = ring_verts[r_i]
        r1 = ring_verts[r_i + 1]
        for s in range(n_seg):
            s_next = (s + 1) % n_seg
            try:
                bm.faces.new((r0[s], r0[s_next], r1[s_next], r1[s]))
            except ValueError:
                pass

    if cap_ends:
        try:
            bm.faces.new(list(reversed(ring_verts[0])))
        except ValueError:
            pass
        try:
            bm.faces.new(ring_verts[-1])
        except ValueError:
            pass

    uv = get_uv_for_color(color_name)
    vset = set(all_verts)
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.smooth = False
            for loop in f.loops:
                loop[uv_layer].uv = uv
    return all_verts


def ellipse_ring(cx, cy, cz, rx, ry, segs=12, rot_x_deg=0.0):
    pts = []
    rx_m = Euler((math.radians(rot_x_deg), 0, 0), "XYZ").to_matrix()
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        p = rx_m @ Vector((rx * math.cos(a), ry * math.sin(a), 0.0))
        pts.append((cx + p.x, cy + p.y, cz + p.z))
    return pts


def add_box(bm, uv_layer, center, size, color_name, rot_deg=(0, 0, 0), vgroup_layer=None, bone_idx=0):
    ret = bmesh.ops.create_cube(bm, size=1.0)
    verts = ret["verts"]
    rot_m = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix()
    c_vec = Vector(center)
    for v in verts:
        p = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
        v.co = rot_m @ p + c_vec
    assign_uv_and_vg(bm, uv_layer, verts, get_uv_for_color(color_name), vgroup_layer, bone_idx)
    return verts


def add_cyl(bm, uv_layer, center, r1, r2, depth, segs, color_name, rot_deg=(0, 0, 0), vgroup_layer=None, bone_idx=0):
    ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=depth)
    verts = ret["verts"]
    rot_m = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix()
    c_vec = Vector(center)
    for v in verts:
        v.co = rot_m @ v.co + c_vec
    assign_uv_and_vg(bm, uv_layer, verts, get_uv_for_color(color_name), vgroup_layer, bone_idx)
    return verts


def add_icosphere(bm, uv_layer, center, radius, subdiv, color_name, scale=(1, 1, 1), vgroup_layer=None, bone_idx=0):
    ret = bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=radius)
    verts = ret["verts"]
    c_vec = Vector(center)
    for v in verts:
        v.co = Vector((v.co.x * scale[0], v.co.y * scale[1], v.co.z * scale[2])) + c_vec
    assign_uv_and_vg(bm, uv_layer, verts, get_uv_for_color(color_name), vgroup_layer, bone_idx)
    return verts


def add_hollow_ring(bm, uv_layer, center, major_r, minor_r, segs, color_name, rot_deg=(0, 0, 0), vgroup_layer=None, bone_idx=0):
    rot_m = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix()
    c_vec = Vector(center)
    ring_verts = []
    for i in range(segs):
        a0 = 2.0 * math.pi * i / segs
        a1 = 2.0 * math.pi * (i + 1) / segs
        mid = 0.5 * (a0 + a1)
        seg_len = 2.0 * major_r * math.sin(math.pi / segs) * 1.12
        px = major_r * math.cos(mid)
        pz = major_r * math.sin(mid)
        ret = bmesh.ops.create_cube(bm, size=1.0)
        verts = ret["verts"]
        local_rot = Euler((0, -mid, 0), "XYZ").to_matrix()
        for v in verts:
            p = Vector((v.co.x * minor_r, v.co.y * minor_r, v.co.z * seg_len))
            v.co = rot_m @ (local_rot @ p + Vector((px, 0, pz))) + c_vec
        ring_verts.extend(verts)
    assign_uv_and_vg(bm, uv_layer, ring_verts, get_uv_for_color(color_name), vgroup_layer, bone_idx)
    return ring_verts


def create_airi_armature_and_mesh(mat_atlas):
    """Construye a Airi (~1.60m, origen en 0,0,0) con lofts anime contorneados y Rig Humanoid."""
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
    b_hips = make_bone("Hips", (0, 0, 0.84), (0, 0, 0.94), b_root)
    b_spine = make_bone("Spine", (0, 0, 0.94), (0, 0, 1.08), b_hips, True)
    b_chest = make_bone("Chest", (0, 0, 1.08), (0, 0, 1.28), b_spine, True)
    b_neck = make_bone("Neck", (0, 0, 1.28), (0, 0, 1.35), b_chest, True)
    b_head = make_bone("Head", (0, 0, 1.35), (0, 0, 1.58), b_neck, True)

    for side, sx in [("L", 1.0), ("R", -1.0)]:
        sh = make_bone(f"Shoulder.{side}", (sx * 0.04, 0, 1.24), (sx * 0.14, 0, 1.24), b_chest)
        ua = make_bone(f"UpperArm.{side}", (sx * 0.14, 0, 1.24), (sx * 0.23, 0, 1.04), sh, True)
        fa = make_bone(f"Forearm.{side}", (sx * 0.23, 0, 1.04), (sx * 0.28, -0.02, 0.86), ua, True)
        ha = make_bone(f"Hand.{side}", (sx * 0.28, -0.02, 0.86), (sx * 0.30, -0.03, 0.79), fa, True)
        make_bone(f"Fingers.{side}", (sx * 0.30, -0.03, 0.79), (sx * 0.31, -0.04, 0.74), ha, True)

    for side, sx in [("L", 1.0), ("R", -1.0)]:
        ul = make_bone(f"UpLeg.{side}", (sx * 0.085, 0, 0.84), (sx * 0.085, 0, 0.46), b_hips)
        lg = make_bone(f"Leg.{side}", (sx * 0.085, 0, 0.46), (sx * 0.085, 0, 0.08), ul, True)
        ft = make_bone(f"Foot.{side}", (sx * 0.085, 0, 0.08), (sx * 0.085, -0.10, 0.02), lg, True)
        make_bone(f"Toe.{side}", (sx * 0.085, -0.10, 0.02), (sx * 0.085, -0.16, 0.02), ft, True)

    bpy.ops.object.mode_set(mode="OBJECT")

    mesh = bpy.data.meshes.new("Airi_Mesh_Data")
    mesh_obj = bpy.data.objects.new("Airi_Mesh", mesh)
    bpy.context.scene.collection.objects.link(mesh_obj)
    mesh_obj.parent = arm_obj
    mod = mesh_obj.modifiers.new("Armature", "ARMATURE")
    mod.object = arm_obj

    bone_names = [b.name for b in arm_data.bones]
    for bname in bone_names:
        mesh_obj.vertex_groups.new(name=bname)
    b_idx = {name: i for i, name in enumerate(bone_names)}

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    deform = bm.verts.layers.deform.new()

    # 1. Falda plisada azul marino (loft con pliegues radiales)
    skirt_rings = [
        ellipse_ring(0, 0, 0.62, 0.21, 0.19, segs=16),
        ellipse_ring(0, 0, 0.74, 0.16, 0.14, segs=16),
        ellipse_ring(0, 0, 0.87, 0.125, 0.095, segs=16),
    ]
    add_loft(bm, uv_layer, skirt_rings, "skirt_navy", deform, [b_idx["Hips"]] * 3)

    # 2. Sueter crema tejido continuo (cintura -> pecho -> hombros) + borde acanalado
    rib_rings = [
        ellipse_ring(0, 0, 0.86, 0.135, 0.100, segs=12),
        ellipse_ring(0, 0, 0.92, 0.130, 0.095, segs=12),
    ]
    add_loft(bm, uv_layer, rib_rings, "sweater_rib", deform, [b_idx["Spine"]] * 2)

    torso_rings = [
        ellipse_ring(0, 0, 0.92, 0.125, 0.092, segs=12),
        ellipse_ring(0, 0, 1.03, 0.128, 0.096, segs=12),
        ellipse_ring(0, -0.01, 1.14, 0.142, 0.110, segs=12),
        ellipse_ring(0, 0, 1.24, 0.148, 0.092, segs=12),
        ellipse_ring(0, 0, 1.28, 0.085, 0.068, segs=12),
    ]
    add_loft(bm, uv_layer, torso_rings, "sweater", deform, [
        b_idx["Spine"], b_idx["Spine"], b_idx["Chest"], b_idx["Chest"], b_idx["Chest"]
    ])

    # Cuello acanalado del sueter + cuello de camisa blanca
    collar_rings = [
        ellipse_ring(0, -0.005, 1.26, 0.078, 0.068, segs=10),
        ellipse_ring(0, -0.005, 1.29, 0.068, 0.060, segs=10),
    ]
    add_loft(bm, uv_layer, collar_rings, "sweater_rib", deform, [b_idx["Chest"], b_idx["Chest"]])
    shirt_rings = [
        ellipse_ring(0, -0.008, 1.285, 0.056, 0.052, segs=10),
        ellipse_ring(0, -0.010, 1.315, 0.062, 0.056, segs=10),
    ]
    add_loft(bm, uv_layer, shirt_rings, "shirt_white", deform, [b_idx["Neck"], b_idx["Neck"]])

    # 3. Cuello y Cabeza Anime Contorneada (menton afinado -> mejillas -> frente -> coronilla)
    neck_rings = [
        ellipse_ring(0, 0, 1.29, 0.042, 0.040, segs=10),
        ellipse_ring(0, 0, 1.36, 0.038, 0.036, segs=10),
    ]
    add_loft(bm, uv_layer, neck_rings, "skin", deform, [b_idx["Neck"], b_idx["Neck"]])

    head_rings = [
        ellipse_ring(0, -0.025, 1.355, 0.032, 0.032, segs=12), # menton suave
        ellipse_ring(0, -0.015, 1.395, 0.078, 0.076, segs=12), # mandibula
        ellipse_ring(0, -0.005, 1.445, 0.106, 0.104, segs=12), # mejillas / ojos
        ellipse_ring(0,  0.000, 1.505, 0.110, 0.112, segs=12), # frente
        ellipse_ring(0,  0.008, 1.560, 0.088, 0.092, segs=12), # parte superior
        ellipse_ring(0,  0.012, 1.590, 0.038, 0.040, segs=12), # coronilla
    ]
    head_verts = add_loft(bm, uv_layer, head_rings, "skin", deform, [b_idx["Head"]] * 6)

    # Recalcular normales hacia afuera antes de proyectar UV del rostro anime
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    head_center = Vector((0, -0.01, 1.465))
    vset_head = set(head_verts)
    for f in bm.faces:
        if all(v in vset_head for v in f.verts):
            if f.normal.y < -0.25:
                for loop in f.loops:
                    rel = loop.vert.co - head_center
                    u = 0.75 + (rel.x / 0.21) * 0.44
                    v = 0.75 + (rel.z / 0.22) * 0.44
                    loop[uv_layer].uv = (max(0.51, min(0.99, u)), max(0.51, min(0.99, v)))

    # Lentes redondos HUECOS + puente + patillas
    for sx in [-1.0, 1.0]:
        add_hollow_ring(bm, uv_layer, (sx * 0.044, -0.114, 1.468), 0.028, 0.0042, 12, "glasses", vgroup_layer=deform, bone_idx=b_idx["Head"])
        add_box(bm, uv_layer, (sx * 0.082, -0.055, 1.472), (0.004, 0.11, 0.004), "glasses", vgroup_layer=deform, bone_idx=b_idx["Head"])
    add_box(bm, uv_layer, (0, -0.114, 1.472), (0.030, 0.004, 0.004), "glasses", vgroup_layer=deform, bone_idx=b_idx["Head"])

    # 4. Cabello castano bob anime en lofts curvos + mechones + 2 broches derechos (-X)
    hair_cap_rings = [
        ellipse_ring(0, 0.020, 1.465, 0.120, 0.122, segs=12),
        ellipse_ring(0, 0.015, 1.525, 0.124, 0.126, segs=12),
        ellipse_ring(0, 0.015, 1.575, 0.104, 0.108, segs=12),
        ellipse_ring(0, 0.015, 1.608, 0.048, 0.052, segs=12),
    ]
    add_loft(bm, uv_layer, hair_cap_rings, "hair", deform, [b_idx["Head"]] * 4)

    # Parte trasera del bob (envuelve atras y los lados con puntas hacia adentro)
    bob_back_rings = [
        ellipse_ring(0, 0.068, 1.335, 0.118, 0.062, segs=10),
        ellipse_ring(0, 0.055, 1.415, 0.124, 0.075, segs=10),
        ellipse_ring(0, 0.045, 1.495, 0.122, 0.082, segs=10),
    ]
    add_loft(bm, uv_layer, bob_back_rings, "hair_dark", deform, [b_idx["Head"]] * 3)

    # Mechones laterales que enmarcan la cara + flequillo en puntas
    for sx in [-1.0, 1.0]:
        side_rings = [
            ellipse_ring(sx * 0.088, -0.028, 1.325, 0.014, 0.028, segs=6),
            ellipse_ring(sx * 0.106, -0.018, 1.410, 0.022, 0.044, segs=6),
            ellipse_ring(sx * 0.102, -0.008, 1.505, 0.024, 0.048, segs=6),
        ]
        add_loft(bm, uv_layer, side_rings, "hair", deform, [b_idx["Head"]] * 3)

    for fx, fz, rot_y in [(-0.058, 1.545, 14), (-0.018, 1.552, 5), (0.022, 1.552, -6), (0.060, 1.542, -15)]:
        add_cyl(bm, uv_layer, (fx, -0.102, fz), 0.008, 0.024, 0.09, 5, "hair_light", rot_deg=(22, rot_y, 0), vgroup_layer=deform, bone_idx=b_idx["Head"])

    # Dos broches crema en lado derecho de Airi (-X)
    add_box(bm, uv_layer, (-0.114, -0.055, 1.525), (0.010, 0.042, 0.008), "hair_clip", rot_deg=(0, 0, -20), vgroup_layer=deform, bone_idx=b_idx["Head"])
    add_box(bm, uv_layer, (-0.112, -0.055, 1.508), (0.010, 0.042, 0.008), "hair_clip", rot_deg=(0, 0, -20), vgroup_layer=deform, bone_idx=b_idx["Head"])

    # 5. Mangas contorneadas del sueter + manos + lapiz amarillo
    for side, sx in [("L", 1.0), ("R", -1.0)]:
        arm_rings = [
            ellipse_ring(sx * 0.14, 0.0, 1.21, 0.052, 0.052, segs=8),
            ellipse_ring(sx * 0.21, 0.0, 1.08, 0.046, 0.046, segs=8),
            ellipse_ring(sx * 0.25, -0.01, 0.96, 0.044, 0.044, segs=8),
            ellipse_ring(sx * 0.28, -0.02, 0.87, 0.036, 0.036, segs=8),
        ]
        add_loft(bm, uv_layer, arm_rings, "sweater", deform, [
            b_idx[f"UpperArm.{side}"], b_idx[f"UpperArm.{side}"],
            b_idx[f"Forearm.{side}"], b_idx[f"Forearm.{side}"]
        ])
        add_cyl(bm, uv_layer, (sx * 0.282, -0.02, 0.855), 0.037, 0.037, 0.032, 8, "sweater_rib", vgroup_layer=deform, bone_idx=b_idx[f"Forearm.{side}"])
        add_box(bm, uv_layer, (sx * 0.295, -0.025, 0.815), (0.032, 0.044, 0.058), "skin", vgroup_layer=deform, bone_idx=b_idx[f"Hand.{side}"])
        add_box(bm, uv_layer, (sx * 0.305, -0.035, 0.760), (0.025, 0.038, 0.046), "skin", vgroup_layer=deform, bone_idx=b_idx[f"Fingers.{side}"])

    add_cyl(bm, uv_layer, (-0.315, -0.055, 0.770), 0.0055, 0.0055, 0.14, 6, "pencil_yellow", rot_deg=(55, 15, 0), vgroup_layer=deform, bone_idx=b_idx["Hand.R"])

    # 6. Piernas, calcetas blancas y mocasines cafes
    for side, sx in [("L", 1.0), ("R", -1.0)]:
        add_cyl(bm, uv_layer, (sx * 0.085, 0, 0.65), 0.046, 0.056, 0.38, 8, "skin", vgroup_layer=deform, bone_idx=b_idx[f"UpLeg.{side}"])
        add_cyl(bm, uv_layer, (sx * 0.085, 0, 0.33), 0.036, 0.044, 0.24, 8, "skin", vgroup_layer=deform, bone_idx=b_idx[f"Leg.{side}"])
        add_cyl(bm, uv_layer, (sx * 0.085, 0, 0.145), 0.036, 0.039, 0.13, 8, "socks_white", vgroup_layer=deform, bone_idx=b_idx[f"Leg.{side}"])
        add_box(bm, uv_layer, (sx * 0.085, -0.035, 0.045), (0.075, 0.13, 0.065), "shoes_brown", vgroup_layer=deform, bone_idx=b_idx[f"Foot.{side}"])
        add_box(bm, uv_layer, (sx * 0.085, -0.125, 0.032), (0.072, 0.065, 0.045), "shoes_brown", vgroup_layer=deform, bone_idx=b_idx[f"Toe.{side}"])

    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh_obj.data.materials.append(mat_atlas)
    return arm_obj, mesh_obj


def create_room_environment(mat_atlas, mat_emissive):
    root = bpy.data.objects.new("Room_Environment", None)
    bpy.context.scene.collection.objects.link(root)

    mesh = bpy.data.meshes.new("Room_Static_Data")
    room_obj = bpy.data.objects.new("Room_Static", mesh)
    bpy.context.scene.collection.objects.link(room_obj)
    room_obj.parent = root

    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # Piso y paredes
    add_box(bm, uv_layer, (0, 0.15, -0.04), (3.6, 3.2, 0.08), "room_floor")
    add_box(bm, uv_layer, (-1.76, 0.15, 1.35), (0.08, 3.2, 2.70), "room_wall")
    add_box(bm, uv_layer, (-1.38, 1.45, 1.35), (0.80, 0.08, 2.70), "room_wall")
    add_box(bm, uv_layer, ( 1.38, 1.45, 1.35), (0.80, 0.08, 2.70), "room_wall")
    add_box(bm, uv_layer, ( 0.00, 1.45, 0.35), (1.96, 0.08, 0.70), "room_wall")
    add_box(bm, uv_layer, ( 0.00, 1.45, 2.45), (1.96, 0.08, 0.50), "room_wall")

    # Gran ventana trasera
    add_box(bm, uv_layer, (0, 1.44, 0.71), (2.00, 0.10, 0.06), "window_frame")
    add_box(bm, uv_layer, (0, 1.44, 2.20), (2.00, 0.10, 0.06), "window_frame")
    add_box(bm, uv_layer, (-0.98, 1.44, 1.45), (0.06, 0.10, 1.50), "window_frame")
    add_box(bm, uv_layer, (-0.58, 1.44, 1.45), (0.04, 0.10, 1.50), "window_frame")
    add_box(bm, uv_layer, ( 0.98, 1.44, 1.45), (0.06, 0.10, 1.50), "window_frame")

    # Cielo degradado al atardecer + nubes rosadas
    add_box(bm, uv_layer, (0, 5.4, 2.40), (7.0, 0.1, 1.4), "sky_top")
    add_box(bm, uv_layer, (0, 5.4, 1.45), (7.0, 0.1, 1.0), "sky_mid")
    add_box(bm, uv_layer, (0, 5.4, 0.65), (7.0, 0.1, 1.0), "sky_horizon")
    add_icosphere(bm, uv_layer, (-0.7, 4.8, 2.10), 0.28, 1, "cloud_pink", scale=(2.0, 0.4, 0.55))
    add_icosphere(bm, uv_layer, ( 0.7, 4.9, 2.25), 0.24, 1, "cloud_pink", scale=(1.7, 0.4, 0.48))

    # Ciudad Low-Poly fuera de la ventana
    add_box(bm, uv_layer, (0, 2.6, 0.45), (5.2, 1.2, 0.05), "city_road")
    bldgs = [
        (-1.2, 3.6, 1.20, 0.55, 0.55, 1.5, "city_bldg_1"),
        (-0.5, 3.3, 1.05, 0.55, 0.50, 1.2, "city_bldg_3"),
        ( 0.2, 3.1, 0.95, 0.65, 0.50, 1.0, "city_bldg_2"),
        ( 0.95, 3.9, 1.45, 0.55, 0.55, 2.0, "city_bldg_1"),
        ( 1.55, 3.6, 1.15, 0.50, 0.50, 1.4, "city_bldg_2"),
    ]
    for bx, by, bz, sx, sy, sz, cname in bldgs:
        add_box(bm, uv_layer, (bx, by, bz), (sx, sy, sz), cname)
    for wx in [-0.62, -0.45, 0.08, 0.28]:
        for wz in [0.92, 1.18]:
            add_box(bm, uv_layer, (wx, 2.83, wz), (0.09, 0.03, 0.12), "city_win_dark")
    for tx in [-0.85, 0.52, 1.22]:
        add_cyl(bm, uv_layer, (tx, 2.45, 0.60), 0.04, 0.04, 0.25, 6, "wood_dark")
        add_icosphere(bm, uv_layer, (tx, 2.45, 0.84), 0.16, 1, "tree_green")

    # Escritorio pegado a Airi (y = -0.22) para ocultar cintura/piernas debajo
    add_box(bm, uv_layer, (0, -0.24, 0.72), (1.42, 0.68, 0.05), "wood_desk")
    for lx in [-0.64, 0.64]:
        for ly in [-0.54, 0.04]:
            add_box(bm, uv_layer, (lx, ly, 0.35), (0.05, 0.05, 0.70), "wood_dark")

    # Silla naranja-cafe facetada detras de Airi
    add_box(bm, uv_layer, (0, 0.24, 0.43), (0.44, 0.42, 0.05), "chair_orange")
    add_box(bm, uv_layer, (0, 0.44, 0.78), (0.42, 0.06, 0.50), "chair_orange", rot_deg=(-8, 0, 0))
    add_cyl(bm, uv_layer, (0, 0.24, 0.21), 0.03, 0.03, 0.40, 6, "lamp_metal")

    # Libros abiertos, cuaderno, lapices, laptop plateada y taza blanca sobre el escritorio
    add_box(bm, uv_layer, (-0.06, -0.15, 0.753), (0.32, 0.22, 0.015), "book_red")
    add_box(bm, uv_layer, (-0.06, -0.15, 0.766), (0.30, 0.20, 0.018), "paper_cream")
    add_box(bm, uv_layer, (-0.38, -0.18, 0.760), (0.26, 0.19, 0.025), "book_teal")
    add_box(bm, uv_layer, (-0.38, -0.18, 0.776), (0.24, 0.17, 0.012), "paper_cream")
    add_box(bm, uv_layer, (0.42, -0.18, 0.753), (0.30, 0.22, 0.014), "laptop_silver")
    add_box(bm, uv_layer, (0.42, -0.28, 0.855), (0.30, 0.014, 0.20), "laptop_silver", rot_deg=(-18, 0, 0))
    add_cyl(bm, uv_layer, (0.58, -0.02, 0.79), 0.044, 0.042, 0.09, 10, "mug_white")
    add_cyl(bm, uv_layer, (0.18, -0.12, 0.752), 0.006, 0.006, 0.14, 6, "pencil_yellow", rot_deg=(90, 0, 22))
    add_cyl(bm, uv_layer, (0.22, -0.06, 0.752), 0.008, 0.008, 0.13, 6, "book_teal", rot_deg=(90, 0, -10))

    # Lampara izquierda + librero izquierdo
    add_cyl(bm, uv_layer, (-0.56, -0.38, 0.755), 0.07, 0.07, 0.02, 8, "lamp_metal")
    add_cyl(bm, uv_layer, (-0.56, -0.40, 0.90), 0.012, 0.012, 0.28, 6, "lamp_metal", rot_deg=(12, 0, 0))
    add_cyl(bm, uv_layer, (-0.53, -0.31, 1.04), 0.035, 0.08, 0.09, 8, "lamp_metal", rot_deg=(125, 0, 0))
    add_box(bm, uv_layer, (-1.45, 1.05, 0.75), (0.36, 0.72, 1.50), "wood_dark")
    add_box(bm, uv_layer, (-1.41, 1.00, 1.12), (0.20, 0.18, 0.24), "book_red")
    add_box(bm, uv_layer, (-1.41, 1.16, 1.10), (0.20, 0.14, 0.20), "book_blue")

    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    room_obj.data.materials.append(mat_atlas)

    em_mesh = bpy.data.meshes.new("Room_Emissive_Data")
    em_obj = bpy.data.objects.new("Room_Emissive", em_mesh)
    bpy.context.scene.collection.objects.link(em_obj)
    em_obj.parent = root
    bm2 = bmesh.new()
    uv2 = bm2.loops.layers.uv.new("UVMap")
    add_box(bm2, uv2, (0.42, -0.27, 0.855), (0.27, 0.008, 0.17), "paper_cream", rot_deg=(-18, 0, 0))
    for wz in [1.42, 1.65, 1.88, 2.10]:
        for wx in [0.82, 0.96, 1.10]:
            add_box(bm2, uv2, (wx, 3.61, wz), (0.06, 0.02, 0.11), "city_win_lit")
    bmesh.ops.triangulate(bm2, faces=bm2.faces)
    bm2.to_mesh(em_mesh)
    bm2.free()
    em_obj.data.materials.append(mat_emissive)

    return root


def set_pose_key(arm_obj, frame, pose_dict):
    pb = arm_obj.pose.bones
    for bname, rot_deg in pose_dict.items():
        if bname in pb:
            b = pb[bname]
            b.rotation_mode = "XYZ"
            b.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
            b.keyframe_insert(data_path="rotation_euler", frame=frame)


def build_animations(arm_obj):
    bpy.context.scene.render.fps = 60
    arm_obj.animation_data_create()

    # Sentada pegada al escritorio con antebrazos apoyados adelante sobre el libro
    SEATED_BASE = {
        "Hips": (0, 0, 0),
        "Spine": (12, 0, 0),
        "Chest": (6, 0, 0),
        "Neck": (-6, 0, 0),
        "Head": (-6, 0, 0),
        "UpLeg.L": (-95, 0, -6),
        "Leg.L": (95, 0, 0),
        "UpLeg.R": (-95, 0, 6),
        "Leg.R": (95, 0, 0),
        "UpperArm.L": (-48, 12, -16),
        "Forearm.L": (-46, 0, 14),
        "UpperArm.R": (-50, -12, 16),
        "Forearm.R": (-50, 0, -14),
    }

    clips = [
        ("anim_studying_idle", 120, [
            (1,   {**SEATED_BASE, "Head": (-8, 4, 2), "Chest": (6, 0, 0)}),
            (60,  {**SEATED_BASE, "Head": (-4, 8, 4), "Chest": (8, 0, 0), "Forearm.L": (-52, 0, 18)}),
            (120, {**SEATED_BASE, "Head": (-8, 4, 2), "Chest": (6, 0, 0)}),
        ]),
        ("anim_writing_notes", 150, [
            (1,   {**SEATED_BASE, "Spine": (14, 0, 0), "Head": (-12, 0, 0), "Forearm.R": (-52, 0, -14)}),
            (45,  {**SEATED_BASE, "Spine": (15, 0, 0), "Head": (-11, -3, 0), "Forearm.R": (-46, 6, -18)}),
            (95,  {**SEATED_BASE, "Spine": (13, 0, 0), "Head": (-8, 3, 2),  "Forearm.R": (-54, -4, -10)}),
            (150, {**SEATED_BASE, "Spine": (14, 0, 0), "Head": (-12, 0, 0), "Forearm.R": (-52, 0, -14)}),
        ]),
        ("anim_chat_greet", 90, [
            (1,   {**SEATED_BASE, "Head": (6, 4, 2), "UpperArm.R": (-50, -12, 16), "Forearm.R": (-50, 0, -14)}),
            (30,  {**SEATED_BASE, "Head": (8, 6, 4), "UpperArm.R": (-45, -20, 68), "Forearm.R": (-92, 0, -15)}),
            (55,  {**SEATED_BASE, "Head": (6, -3, -2), "UpperArm.R": (-45, -20, 68), "Forearm.R": (-75, 0, -28)}),
            (90,  {**SEATED_BASE, "Head": (6, 4, 2), "UpperArm.R": (-50, -12, 16), "Forearm.R": (-50, 0, -14)}),
        ]),
        ("anim_thinking", 140, [
            (1,   {**SEATED_BASE, "Head": (4, 8, 6), "UpperArm.R": (-50, -15, 30), "Forearm.R": (-108, 0, -8)}),
            (70,  {**SEATED_BASE, "Head": (7, 12, 10), "UpperArm.R": (-52, -15, 30), "Forearm.R": (-112, 0, -5)}),
            (140, {**SEATED_BASE, "Head": (4, 8, 6), "UpperArm.R": (-50, -15, 30), "Forearm.R": (-108, 0, -8)}),
        ]),
        ("anim_idle_sitting", 100, [
            (1,   {**SEATED_BASE, "Head": (-2, -6, 0), "Chest": (5, 0, 0)}),
            (50,  {**SEATED_BASE, "Head": (0, 8, -3), "Chest": (7, 0, 0)}),
            (100, {**SEATED_BASE, "Head": (-2, -6, 0), "Chest": (5, 0, 0)}),
        ]),
    ]

    for clip_name, end_frame, keyframes in clips:
        action = bpy.data.actions.new(name=clip_name)
        arm_obj.animation_data.action = action
        for b in arm_obj.pose.bones:
            b.rotation_mode = "XYZ"
            b.rotation_euler = (0, 0, 0)
        # En espacio local del hueso Hips (que apunta +Z), -Y local = bajar en Z mundo, -Z local = atras en Y mundo (sobre la silla)
        hips = arm_obj.pose.bones["Hips"]
        hips.location = (0.0, -0.35, -0.22)
        hips.keyframe_insert(data_path="location", frame=1)
        hips.keyframe_insert(data_path="location", frame=end_frame)

        for f, pdict in keyframes:
            set_pose_key(arm_obj, f, pdict)

        track = arm_obj.animation_data.nla_tracks.new()
        track.name = clip_name
        strip = track.strips.new(clip_name, 1, action)
        strip.action_frame_end = end_frame
        arm_obj.animation_data.action = None


def count_tris():
    return sum(
        sum(len(p.vertices) - 2 for p in obj.data.polygons)
        for obj in bpy.data.objects if obj.type == "MESH"
    )


def render_preview():
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items] else "BLENDER_EEVEE"
    scene.render.resolution_x = 720
    scene.render.resolution_y = 1280
    scene.render.filepath = PREVIEW_PNG

    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_data.lens = 38.0
    cam = bpy.data.objects.new("PreviewCam", cam_data)
    scene.collection.objects.link(cam)
    cam.location = Vector((0.45, -1.45, 1.32))
    direction = Vector((0.0, 0.05, 0.90)) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam

    light_data = bpy.data.lights.new("Sun", "SUN")
    light_data.energy = 2.0
    light = bpy.data.objects.new("Sun", light_data)
    scene.collection.objects.link(light)
    light.rotation_euler = Euler((math.radians(55), 0, math.radians(-30)), "XYZ")

    fill_data = bpy.data.lights.new("Fill", "AREA")
    fill_data.energy = 60.0
    fill_data.size = 3.0
    fill = bpy.data.objects.new("Fill", fill_data)
    scene.collection.objects.link(fill)
    fill.location = Vector((0.8, -1.8, 2.0))
    fill.rotation_euler = (Vector((0, 0.1, 1.0)) - fill.location).to_track_quat("-Z", "Y").to_euler()

    if scene.world is None:
        scene.world = bpy.data.worlds.new("World")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.60, 0.54, 0.65, 1.0)
        bg.inputs["Strength"].default_value = 0.9

    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam, do_unlink=True)
    bpy.data.objects.remove(light, do_unlink=True)
    bpy.data.objects.remove(fill, do_unlink=True)


def main():
    clear_scene()
    mat_atlas, mat_emissive = create_atlas_material()
    arm_obj, _ = create_airi_armature_and_mesh(mat_atlas)
    create_room_environment(mat_atlas, mat_emissive)
    build_animations(arm_obj)

    tris = count_tris()
    print(f"TOTAL_TRIANGLES={tris}")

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
    render_preview()
    print(f"RENDERED_PREVIEW={PREVIEW_PNG}")


if __name__ == "__main__":
    main()
