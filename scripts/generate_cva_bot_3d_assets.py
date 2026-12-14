"""
WATER ACTION 360 - CVA BOT UPGRADE: Headless Blender 5.2 3D Asset Generator
Builds:
  1. 6 Hexagonal Ribboned 3D GLB Badges (matching the 6 visual sketches in F:\STEM\HOA HOA):
     - badge_01_explorer.glb        (Nhà khám phá / Explorer - Royal Blue + Open Book)
     - badge_02_water_hero.glb      (Dũng sĩ giọt nước / Water Hero - Aqua Cyan + Water Droplet)
     - badge_03_young_scientist.glb (Nhà khoa học nhí / Young Scientist - Violet Purple + Lab Flask)
     - badge_04_green_warrior.glb   (Chiến binh xanh / Green Warrior - Emerald Green + Eco Leaf)
     - badge_05_stem_innovator.glb  (Nhà sáng tạo STEM / STEM Innovator - Golden Amber + Lightbulb)
     - badge_06_life_ambassador.glb (Đại sứ sự sống / Life Ambassador - Deep Teal + Globe Grid)
  2. 2 Interactive 3D Mascot Models:
     - cva_bot_nam.glb (CVA Bot Nam - Explorer)
     - cva_bot_nu.glb  (CVA Bot Nữ - Young Scientist)
"""
import math
import shutil
from pathlib import Path
import bpy

ROOT = Path(__file__).resolve().parents[1]
BLEND_DIR = ROOT / "assets" / "models" / "blend"
GLB_DIR = ROOT / "assets" / "models" / "glb"
PUBLIC_GLB_DIR = ROOT / "frontend" / "public" / "models"

for d in (BLEND_DIR, GLB_DIR, PUBLIC_GLB_DIR):
    d.mkdir(parents=True, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_mat(name: str, rgba, metallic=0.2, roughness=0.3, emission_strength=0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
        if emission_strength > 0:
            if "Emission Color" in bsdf.inputs:
                bsdf.inputs["Emission Color"].default_value = rgba
            if "Emission Strength" in bsdf.inputs:
                bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def prep(obj, name: str, mat, bevel=0.012):
    obj.name = name
    if obj.data:
        obj.data.name = f"{name}_Mesh"
        if obj.data.materials:
            obj.data.materials[0] = mat
        else:
            obj.data.materials.append(mat)
        for p in obj.data.polygons:
            p.use_smooth = True
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    if bevel > 0:
        b = obj.modifiers.new(name="Bevel", type="BEVEL")
        b.width = bevel
        b.segments = 2
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.02)
    bpy.ops.object.mode_set(mode="OBJECT")
    obj.select_set(False)
    return obj


def export_glb(slug: str):
    blend_p = BLEND_DIR / f"{slug}.blend"
    glb_p = GLB_DIR / f"{slug}.glb"
    pub_p = PUBLIC_GLB_DIR / f"{slug}.glb"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_p))
    bpy.ops.export_scene.gltf(filepath=str(glb_p), export_format="GLB", export_apply=True, export_yup=True)
    shutil.copy2(glb_p, pub_p)
    print(f"[CVA-3D] Exported {slug}.glb ({glb_p.stat().st_size // 1024} KB)")


def build_hex_badge_base(primary_rgb, ribbon_rgb):
    mat_body = make_mat("BadgeBody", (*primary_rgb, 1.0), metallic=0.55, roughness=0.22)
    mat_rim = make_mat("BadgeSilverRim", (0.94, 0.97, 1.0, 1.0), metallic=0.85, roughness=0.16)
    mat_ribbon = make_mat("BadgeRibbon", (*ribbon_rgb, 1.0), metallic=0.25, roughness=0.4)
    mat_white = make_mat("EmblemWhite", (0.98, 0.99, 1.0, 1.0), metallic=0.18, roughness=0.22)

    # Outer Hexagon standing upright facing +Y / +Z (we rotate X=90 so front faces +Z in glTF Y-up!)
    rx = math.radians(90)
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.95, depth=0.18, location=(0, 0, 0.25), rotation=(rx, 0, 0))
    prep(bpy.context.active_object, "HexOuterPlate", mat_body, bevel=0.02)

    # Inner Raised Silver/White Rim Hexagon
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.80, depth=0.21, location=(0, 0, 0.25), rotation=(rx, 0, 0))
    prep(bpy.context.active_object, "HexRimRing", mat_rim, bevel=0.015)

    # Inner Core Plate
    bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.72, depth=0.23, location=(0, 0, 0.25), rotation=(rx, 0, 0))
    prep(bpy.context.active_object, "HexInnerCore", mat_body, bevel=0.012)

    # Left & Right Bottom Ribbons
    for side, sx, ang in (("Left", -0.28, math.radians(14)), ("Right", 0.28, math.radians(-14))):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx, 0.02, -0.68), rotation=(0, ang, 0))
        rib = bpy.context.active_object
        rib.scale = (0.30, 0.08, 0.62)
        bpy.ops.object.transform_apply(scale=True)
        prep(rib, f"Ribbon_{side}", mat_ribbon, bevel=0.01)

    return mat_white, mat_rim


def build_all_6_badges():
    rx = math.radians(90)

    # 1. Nhà khám phá (Explorer - Royal Blue + Open Book)
    clear_scene()
    mw, _ = build_hex_badge_base((0.08, 0.38, 0.76), (0.22, 0.54, 0.88))
    for side, sx, ry in (("L", -0.20, math.radians(-14)), ("R", 0.20, math.radians(14))):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx, -0.14, 0.25), rotation=(0, ry, 0))
        pg = bpy.context.active_object
        pg.scale = (0.34, 0.07, 0.42)
        bpy.ops.object.transform_apply(scale=True)
        prep(pg, f"BookPage_{side}", mw, bevel=0.01)
    export_glb("badge_01_explorer")

    # 2. Dũng sĩ giọt nước (Water Hero - Aqua Cyan + Teardrop)
    clear_scene()
    mw, _ = build_hex_badge_base((0.02, 0.56, 0.82), (0.12, 0.68, 0.92))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.24, location=(0, -0.14, 0.14))
    prep(bpy.context.active_object, "DropBase", mw, bevel=0.0)
    bpy.ops.mesh.primitive_cone_add(radius1=0.22, radius2=0.01, depth=0.38, location=(0, -0.14, 0.40))
    prep(bpy.context.active_object, "DropTip", mw, bevel=0.0)
    export_glb("badge_02_water_hero")

    # 3. Nhà khoa học nhí (Young Scientist - Purple + Erlenmeyer Lab Flask)
    clear_scene()
    mw, _ = build_hex_badge_base((0.46, 0.22, 0.74), (0.58, 0.36, 0.86))
    bpy.ops.mesh.primitive_cone_add(radius1=0.32, radius2=0.10, depth=0.44, location=(0, -0.14, 0.14))
    prep(bpy.context.active_object, "FlaskCone", mw, bevel=0.01)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.09, depth=0.24, location=(0, -0.14, 0.44))
    prep(bpy.context.active_object, "FlaskNeck", mw, bevel=0.008)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.13, depth=0.05, location=(0, -0.14, 0.56))
    prep(bpy.context.active_object, "FlaskLip", mw, bevel=0.006)
    export_glb("badge_03_young_scientist")

    # 4. Chiến binh xanh (Green Warrior - Emerald Green + Eco Leaf)
    clear_scene()
    mw, _ = build_hex_badge_base((0.12, 0.58, 0.28), (0.24, 0.72, 0.38))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.30, location=(0, -0.14, 0.26))
    lf = bpy.context.active_object
    lf.scale = (0.72, 0.30, 1.25)
    lf.rotation_euler = (0, math.radians(-25), 0)
    bpy.ops.object.transform_apply(scale=True, rotation=True)
    prep(lf, "EcoLeaf", mw, bevel=0.0)
    export_glb("badge_04_green_warrior")

    # 5. Nhà sáng tạo STEM (STEM Innovator - Golden Amber + Lightbulb)
    clear_scene()
    mw, _ = build_hex_badge_base((0.84, 0.56, 0.08), (0.94, 0.68, 0.18))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.25, location=(0, -0.14, 0.34))
    prep(bpy.context.active_object, "BulbGlass", mw, bevel=0.0)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.13, depth=0.18, location=(0, -0.14, 0.06))
    prep(bpy.context.active_object, "BulbBase", mw, bevel=0.008)
    export_glb("badge_05_stem_innovator")

    # 6. Đại sứ sự sống (Life Ambassador - Deep Teal + Globe Grid)
    clear_scene()
    mw, mrim = build_hex_badge_base((0.04, 0.54, 0.52), (0.12, 0.68, 0.65))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.30, location=(0, -0.14, 0.25))
    prep(bpy.context.active_object, "GlobeSphere", mw, bevel=0.0)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.32, minor_radius=0.025, location=(0, -0.14, 0.25), rotation=(rx, 0, 0))
    prep(bpy.context.active_object, "GlobeRing1", mrim, bevel=0.0)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.32, minor_radius=0.022, location=(0, -0.14, 0.25))
    prep(bpy.context.active_object, "GlobeRing2", mrim, bevel=0.0)
    export_glb("badge_06_life_ambassador")


def build_cva_bot_mascot(slug: str, is_female: bool):
    clear_scene()
    skin_blue = make_mat("WaterDropHead", (0.28, 0.76, 0.98, 1.0) if not is_female else (0.48, 0.84, 0.99, 1.0), 0.12, 0.22)
    suit_white = make_mat("StemSuit", (0.95, 0.97, 1.0, 1.0), 0.1, 0.35)
    accent = make_mat("AccentTrim", (0.04, 0.42, 0.82, 1.0) if not is_female else (0.58, 0.36, 0.88, 1.0), 0.3, 0.28)
    pack_gold = make_mat("PackMat", (0.96, 0.72, 0.12, 1.0) if not is_female else (0.96, 0.42, 0.68, 1.0), 0.2, 0.32)
    eye_dark = make_mat("EyeDark", (0.06, 0.10, 0.22, 1.0), 0.05, 0.1)
    leaf_green = make_mat("EcoGreen", (0.14, 0.72, 0.32, 1.0), 0.05, 0.4)

    # Pedestal
    bpy.ops.mesh.primitive_cylinder_add(radius=0.72, depth=0.08, location=(0, 0, 0.04))
    prep(bpy.context.active_object, "MascotPedestal", accent, bevel=0.015)

    # Water-drop Head + Top Tip
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.46, location=(0, 0, 1.32))
    prep(bpy.context.active_object, "HeadSphere", skin_blue, bevel=0.0)
    bpy.ops.mesh.primitive_cone_add(radius1=0.38, radius2=0.02, depth=0.52, location=(0, 0, 1.72))
    prep(bpy.context.active_object, "WaterDropCrest", skin_blue, bevel=0.0)

    # Big Cheerful Eyes
    for side, ex in (("L", -0.16), ("R", 0.16)):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.085, location=(ex, -0.40, 1.32))
        prep(bpy.context.active_object, f"Eye_{side}", eye_dark, bevel=0.0)

    # Headphones
    for side, hx in (("L", -0.47), ("R", 0.47)):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.13, depth=0.10, location=(hx, 0, 1.32), rotation=(0, math.radians(90), 0))
        prep(bpy.context.active_object, f"Headphone_{side}", suit_white, bevel=0.01)

    if not is_female:
        # Explorer Goggles on forehead
        for side, gx in (("L", -0.16), ("R", 0.16)):
            bpy.ops.mesh.primitive_torus_add(major_radius=0.11, minor_radius=0.03, location=(gx, -0.36, 1.56), rotation=(math.radians(75), 0, 0))
            prep(bpy.context.active_object, f"Goggle_{side}", suit_white, bevel=0.0)
        # Yellow Explorer Backpack
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0.26, 0.76))
        bp = bpy.context.active_object
        bp.scale = (0.46, 0.22, 0.48)
        bpy.ops.object.transform_apply(scale=True)
        prep(bp, "ExplorerBackpack", pack_gold, bevel=0.02)
    else:
        # Pink Bow & Green Leaf Clip + Floating Glowing Water Orb
        for side, bx in (("L", -0.12), ("R", 0.12)):
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.11, location=(bx, -0.18, 1.78))
            bw = bpy.context.active_object
            bw.scale = (1.2, 0.5, 0.8)
            bpy.ops.object.transform_apply(scale=True)
            prep(bw, f"PinkBow_{side}", pack_gold, bevel=0.0)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.12, location=(0.46, -0.28, 0.88))
        prep(bpy.context.active_object, "GlowingWaterOrb", make_mat("OrbGlow", (0.2, 0.88, 1.0, 1.0), 0.1, 0.1, emission_strength=1.5), bevel=0.0)

    # Torso & Eco Emblem
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.34, radius2=0.28, depth=0.56, location=(0, 0, 0.72))
    prep(bpy.context.active_object, "StemTorso", suit_white, bevel=0.015)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.09, depth=0.04, location=(0, -0.30, 0.76), rotation=(math.radians(90), 0, 0))
    prep(bpy.context.active_object, "EcoChestEmblem", leaf_green, bevel=0.005)

    # Arms & Boots
    for side, ax in (("L", -0.40), ("R", 0.40)):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.08, depth=0.38, location=(ax, -0.05, 0.76), rotation=(0, math.radians(24 if ax > 0 else -24), 0))
        prep(bpy.context.active_object, f"Arm_{side}", skin_blue, bevel=0.01)
    for side, lx in (("L", -0.15), ("R", 0.15)):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.11, depth=0.36, location=(lx, 0, 0.26))
        prep(bpy.context.active_object, f"Boot_{side}", accent, bevel=0.01)

    export_glb(slug)


if __name__ == "__main__":
    build_all_6_badges()
    build_cva_bot_mascot("cva_bot_nam", is_female=False)
    build_cva_bot_mascot("cva_bot_nu", is_female=True)
    print("[SUCCESS] Generated all 6 Hexagonal 3D GLB Badges + CVA Bot Nam & Nữ 3D GLB Mascots!")
