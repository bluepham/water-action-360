"""
WATER ACTION 360 - Headless Blender 5.2 Procedural CAD/PBR 3D STEM Asset Pipeline
Generates all 15 educational STEM 3D models with named sub-components, UV mapping,
beveled engineering geometry, and Principled BSDF PBR materials (metal, PVC, acrylic glass,
water, gravel, sand, activated carbon, foliage, solar cells, soil strata).
Outputs:
  - assets/models/blend/<slug>.blend
  - assets/models/glb/<slug>.glb
  - frontend/public/models/<slug>.glb
"""
import math
import shutil
from pathlib import Path
import bpy
import bmesh

ROOT = Path(__file__).resolve().parents[1]
BLEND_DIR = ROOT / "assets" / "models" / "blend"
GLB_DIR = ROOT / "assets" / "models" / "glb"
PUBLIC_GLB_DIR = ROOT / "frontend" / "public" / "models"

for d in (BLEND_DIR, GLB_DIR, PUBLIC_GLB_DIR):
    d.mkdir(parents=True, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_pbr_mat(name: str, rgba=(0.8, 0.8, 0.8, 1.0), metallic=0.0, roughness=0.4, transmission=0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    bsdf = nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
        if "Alpha" in bsdf.inputs:
            bsdf.inputs["Alpha"].default_value = rgba[3]
        if transmission > 0:
            for t_key in ("Transmission Weight", "Transmission"):
                if t_key in bsdf.inputs:
                    bsdf.inputs[t_key].default_value = transmission
                    break
    if rgba[3] < 0.99:
        if hasattr(mat, "blend_method"):
            mat.blend_method = "BLEND"
    return mat


def finalize_obj(obj, name: str, mat, bevel_width: float = 0.015):
    obj.name = name
    if obj.data:
        obj.data.name = f"{name}_Mesh"
    if mat:
        if obj.data.materials:
            obj.data.materials[0] = mat
        else:
            obj.data.materials.append(mat)

    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    # Apply smooth shading + auto UV projection
    for poly in obj.data.polygons:
        poly.use_smooth = True
    if bevel_width > 0:
        bev = obj.modifiers.new(name="Bevel", type="BEVEL")
        bev.width = bevel_width
        bev.segments = 2
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.02)
    bpy.ops.object.mode_set(mode="OBJECT")
    obj.select_set(False)
    return obj


def add_box(name: str, loc, size, mat, rot=(0, 0, 0), bevel=0.015):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.scale = (size[0], size[1], size[2])
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finalize_obj(obj, name, mat, bevel)


def add_cyl(name: str, loc, radius: float, depth: float, mat, rot=(0, 0, 0), verts=32, bevel=0.01):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
    obj = bpy.context.active_object
    return finalize_obj(obj, name, mat, bevel)


def add_sphere(name: str, loc, radius: float, mat, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=radius, location=loc)
    obj = bpy.context.active_object
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finalize_obj(obj, name, mat, bevel_width=0.0)


def add_torus(name: str, loc, major_r: float, minor_r: float, mat, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=major_r, minor_radius=minor_r, location=loc, rotation=rot)
    obj = bpy.context.active_object
    return finalize_obj(obj, name, mat, bevel_width=0.0)


def export_model(slug: str):
    blend_path = BLEND_DIR / f"{slug}.blend"
    glb_path = GLB_DIR / f"{slug}.glb"
    pub_path = PUBLIC_GLB_DIR / f"{slug}.glb"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    bpy.ops.export_scene.gltf(
        filepath=str(glb_path),
        export_format="GLB",
        export_apply=True,
        export_yup=True,
    )
    shutil.copy2(glb_path, pub_path)
    print(f"[Blender 5.2] Exported {slug}.glb ({glb_path.stat().st_size // 1024} KB)")


def mats_palette():
    return {
        "base_slab": make_pbr_mat("BaseSlab", (0.88, 0.93, 0.96, 1.0), 0.05, 0.55),
        "roof_blue": make_pbr_mat("RoofMetal", (0.04, 0.36, 0.68, 1.0), 0.55, 0.32),
        "wall_cream": make_pbr_mat("HouseWall", (0.95, 0.96, 0.98, 1.0), 0.0, 0.65),
        "pvc_gray": make_pbr_mat("PVC Pipe", (0.72, 0.78, 0.84, 1.0), 0.1, 0.28),
        "pvc_blue": make_pbr_mat("WaterPipeBlue", (0.02, 0.58, 0.88, 1.0), 0.15, 0.25),
        "steel": make_pbr_mat("StainlessSteel", (0.78, 0.82, 0.86, 1.0), 0.88, 0.22),
        "brass": make_pbr_mat("BrassValve", (0.85, 0.62, 0.18, 1.0), 0.82, 0.28),
        "red_valve": make_pbr_mat("ValveWheelRed", (0.86, 0.16, 0.18, 1.0), 0.35, 0.35),
        "glass": make_pbr_mat("AcrylicGlass", (0.84, 0.95, 1.0, 0.32), 0.05, 0.08, transmission=0.75),
        "water_clean": make_pbr_mat("CleanWater", (0.04, 0.64, 0.92, 0.68), 0.05, 0.12, transmission=0.55),
        "water_raw": make_pbr_mat("RawWater", (0.36, 0.52, 0.42, 0.78), 0.02, 0.25),
        "tank_teal": make_pbr_mat("StorageTankTeal", (0.05, 0.62, 0.62, 0.88), 0.15, 0.25),
        "gravel": make_pbr_mat("CoarseGravel", (0.52, 0.50, 0.48, 1.0), 0.0, 0.85),
        "sand": make_pbr_mat("QuartzSand", (0.86, 0.76, 0.52, 1.0), 0.0, 0.78),
        "carbon": make_pbr_mat("ActivatedCarbon", (0.12, 0.13, 0.15, 1.0), 0.05, 0.82),
        "soil": make_pbr_mat("RichSoil", (0.34, 0.23, 0.15, 1.0), 0.0, 0.9),
        "clay": make_pbr_mat("ClayStrata", (0.58, 0.38, 0.24, 1.0), 0.0, 0.8),
        "bedrock": make_pbr_mat("Bedrock", (0.28, 0.30, 0.34, 1.0), 0.1, 0.85),
        "green": make_pbr_mat("EcoFoliage", (0.14, 0.64, 0.28, 1.0), 0.0, 0.6),
        "solar": make_pbr_mat("SolarCell", (0.06, 0.16, 0.38, 1.0), 0.65, 0.18),
        "yellow_warn": make_pbr_mat("AmberHighlight", (0.96, 0.62, 0.05, 1.0), 0.15, 0.35),
        "purple_ind": make_pbr_mat("PurpleIndicator", (0.52, 0.24, 0.72, 0.85), 0.05, 0.2),
    }


def build_01_rainwater():
    clear_scene()
    m = mats_palette()
    add_box("BaseGround", (0, 0, -0.05), (3.8, 3.0, 0.1), m["base_slab"])
    add_box("HouseStructure", (-0.3, -0.2, 0.9), (2.2, 1.8, 1.8), m["wall_cream"])
    add_box("Roof", (-0.25, -0.2, 2.05), (2.6, 2.1, 0.12), m["roof_blue"], rot=(0, math.radians(16), 0))
    add_cyl("Gutter", (1.02, -0.2, 1.66), 0.08, 2.05, m["steel"], rot=(math.radians(90), 0, 0))
    add_box("PrimaryFilter", (1.05, 0.65, 1.48), (0.28, 0.28, 0.24), m["yellow_warn"])
    add_cyl("Downspout", (1.05, 0.65, 1.05), 0.055, 0.9, m["pvc_gray"])
    add_cyl("FirstFlush", (1.28, 0.65, 0.55), 0.09, 0.95, m["pvc_blue"])
    add_cyl("StorageTank", (0.25, 0.95, 0.68), 0.58, 1.32, m["tank_teal"])
    add_cyl("FlowMeter", (0.88, 0.95, 0.42), 0.09, 0.14, m["brass"], rot=(0, math.radians(90), 0))
    add_cyl("OutletTap", (1.12, 0.95, 0.35), 0.045, 0.24, m["red_valve"], rot=(0, math.radians(90), 0))
    export_model("model_01_rainwater")


def build_02_filtration():
    clear_scene()
    m = mats_palette()
    add_box("LabStand", (0, 0, -0.05), (2.2, 2.2, 0.1), m["base_slab"])
    for sx in (-0.52, 0.52):
        add_cyl(f"FramePost_{sx}", (sx, 0, 1.15), 0.035, 2.3, m["steel"])
    add_cyl("AcrylicColumn", (0, 0, 1.38), 0.44, 1.75, m["glass"])
    add_cyl("TopGravel", (0, 0, 1.88), 0.40, 0.24, m["gravel"])
    add_cyl("QuartzSand", (0, 0, 1.54), 0.40, 0.38, m["sand"])
    add_cyl("ActivatedCarbon", (0, 0, 1.16), 0.40, 0.34, m["carbon"])
    add_cyl("SupportGravel", (0, 0, 0.80), 0.40, 0.28, m["gravel"])
    add_cyl("CleanBeaker", (0, 0, 0.25), 0.34, 0.45, m["water_clean"])
    export_model("model_02_filtration")


def build_03_drip_irrigation():
    clear_scene()
    m = mats_palette()
    add_box("GardenBase", (0, 0, -0.05), (4.0, 2.8, 0.1), m["base_slab"])
    add_cyl("HeaderTank", (-1.45, 0, 1.25), 0.45, 1.0, m["tank_teal"])
    add_box("TankTower", (-1.45, 0, 0.38), (0.7, 0.7, 0.75), m["steel"])
    add_torus("MainValve", (-0.85, 0, 0.55), 0.11, 0.03, m["red_valve"], rot=(math.radians(90), 0, 0))
    for idx, y_off in enumerate((-0.7, 0.0, 0.7)):
        add_box(f"PlantBeds_{idx}" if idx else "PlantBeds", (0.55, y_off, 0.15), (2.4, 0.46, 0.28), m["soil"])
        add_cyl(f"DripLines_{idx}" if idx else "DripLines", (0.55, y_off, 0.33), 0.025, 2.35, m["pvc_blue"], rot=(0, math.radians(90), 0))
        for px in (-0.35, 0.25, 0.85, 1.4):
            add_sphere(f"Plant_{idx}_{px}", (px, y_off, 0.50), 0.17, m["green"], scale=(1.0, 1.0, 1.25))
    add_cyl("Emitters", (0.25, 0.0, 0.35), 0.05, 0.08, m["yellow_warn"])
    export_model("model_03_drip_irrigation")


def build_04_ph_experiment():
    clear_scene()
    m = mats_palette()
    add_box("LabTray", (0, 0, -0.04), (3.0, 2.0, 0.08), m["base_slab"])
    beaker_cols = [
        ("Acid", (0.90, 0.25, 0.22, 0.75)),
        ("Neutral", (0.20, 0.72, 0.42, 0.75)),
        ("Base", (0.36, 0.22, 0.78, 0.75)),
    ]
    for i, (tag, rgba) in enumerate(beaker_cols):
        bx = (i - 1) * 0.78
        add_cyl("SolutionBeakers" if i == 1 else f"Beaker_{tag}", (bx, 0.1, 0.35), 0.25, 0.62, m["glass"])
        add_cyl(f"Liquid_{tag}", (bx, 0.1, 0.26), 0.22, 0.42, make_pbr_mat(f"Liq_{tag}", rgba, 0.0, 0.15))
    add_box("IndicatorStrip", (0, 0.1, 0.92), (0.12, 0.02, 0.55), m["yellow_warn"])
    add_box("ColorChart", (0, -0.68, 0.75), (2.2, 0.08, 0.95), m["wall_cream"])
    export_model("model_04_ph_experiment")


def build_05_leak_detector():
    clear_scene()
    m = mats_palette()
    add_box("PipeFloor", (0, 0, -0.05), (3.8, 2.0, 0.1), m["base_slab"])
    add_cyl("MainPipe", (0, 0, 0.75), 0.09, 3.2, m["pvc_blue"], rot=(0, math.radians(90), 0))
    add_torus("IsolationValve", (-1.15, 0, 0.95), 0.15, 0.035, m["red_valve"])
    add_cyl("FlowSensor", (-0.45, 0, 0.92), 0.13, 0.22, m["brass"])
    add_cyl("LeakJoint", (0.45, 0, 0.75), 0.13, 0.28, m["yellow_warn"], rot=(0, math.radians(90), 0))
    add_cyl("ConsumerTap", (1.45, 0, 0.65), 0.06, 0.35, m["steel"])
    export_model("model_05_leak_detector")


def build_06_wastewater_plant():
    clear_scene()
    m = mats_palette()
    add_box("PlantPad", (0, 0, -0.05), (4.6, 2.2, 0.1), m["base_slab"])
    add_box("BarScreen", (-1.75, 0, 0.42), (0.65, 1.0, 0.82), m["steel"])
    add_cyl("PrimarySettler", (-0.88, 0, 0.40), 0.42, 0.78, m["water_raw"])
    add_box("BioAeration", (0.05, 0, 0.42), (0.85, 1.1, 0.82), m["tank_teal"])
    add_box("SandFilter", (1.0, 0, 0.40), (0.72, 0.95, 0.78), m["sand"])
    add_cyl("UVDisinfection", (1.82, 0, 0.38), 0.32, 0.72, m["water_clean"])
    export_model("model_06_wastewater_plant")


def build_07_water_cycle():
    clear_scene()
    m = mats_palette()
    add_box("AquiferLayer", (0, 0, 0.12), (4.0, 2.6, 0.24), m["pvc_blue"])
    add_box("LandBase", (-0.6, 0, 0.42), (2.6, 2.6, 0.36), m["soil"])
    add_box("SunEvaporation", (1.25, 0, 0.36), (1.3, 2.5, 0.26), m["water_clean"])
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.95, radius2=0.12, depth=1.35, location=(-1.05, -0.2, 1.25))
    finalize_obj(bpy.context.active_object, "MountainRunoff", m["gravel"], bevel_width=0.02)
    add_sphere("ForestInfiltration", (-0.55, 0.55, 0.85), 0.32, m["green"])
    add_sphere("RainClouds", (-0.85, 0, 2.25), 0.45, m["wall_cream"], scale=(1.6, 1.0, 0.65))
    export_model("model_07_water_cycle")


def build_08_river_ecosystem():
    clear_scene()
    m = mats_palette()
    add_box("RiverBanks", (0, 0, 0.15), (3.8, 2.6, 0.3), m["soil"])
    add_box("WaterBody", (0, 0, 0.38), (3.2, 1.8, 0.38), m["water_clean"])
    add_sphere("AquaticPlants", (-0.55, 0.3, 0.42), 0.25, m["green"])
    add_cyl("DischargePipe", (-1.55, -0.5, 0.68), 0.11, 0.55, m["pvc_gray"], rot=(0, math.radians(90), 0))
    add_box("AlgaeLayer", (0.55, 0.0, 0.59), (1.1, 0.9, 0.04), m["green"])
    export_model("model_08_river_ecosystem")


def build_09_groundwater():
    clear_scene()
    m = mats_palette()
    add_box("Bedrock", (0, 0, 0.15), (2.8, 2.2, 0.3), m["bedrock"])
    add_box("AquiferSand", (0, 0, 0.55), (2.8, 2.2, 0.5), m["water_clean"])
    add_box("ClayLayer", (0, 0, 0.98), (2.8, 2.2, 0.35), m["clay"])
    add_box("TopSoil", (0, 0, 1.32), (2.8, 2.2, 0.32), m["green"])
    add_cyl("ExtractionWell", (0.2, 0, 1.15), 0.12, 1.85, m["steel"])
    export_model("model_09_groundwater")


def build_10_eco_house():
    clear_scene()
    m = mats_palette()
    add_box("HouseSlab", (0, 0, -0.05), (3.8, 2.8, 0.1), m["base_slab"])
    add_box("KitchenZone", (-1.05, 0.2, 0.48), (1.1, 1.2, 0.92), m["pvc_blue"])
    add_box("BathroomZone", (0.15, -0.3, 0.55), (1.1, 1.2, 1.05), m["tank_teal"])
    add_box("GardenZone", (1.35, 0.3, 0.25), (1.0, 1.4, 0.45), m["green"])
    export_model("model_10_eco_house")


def build_11_green_school():
    clear_scene()
    m = mats_palette()
    add_box("CampusGround", (0, 0, -0.05), (4.4, 3.2, 0.1), m["base_slab"])
    add_box("SchoolBuilding", (0, -0.65, 0.85), (2.8, 1.1, 1.65), m["wall_cream"])
    add_box("SchoolRoof", (0, -0.65, 1.75), (3.0, 1.25, 0.14), m["roof_blue"])
    add_box("WashStation", (-1.25, 0.65, 0.42), (0.95, 0.55, 0.78), m["pvc_blue"])
    add_cyl("UndergroundCistern", (1.35, 0.55, 0.52), 0.45, 0.95, m["tank_teal"])
    add_box("SchoolGarden", (0.1, 0.85, 0.22), (1.3, 0.75, 0.38), m["green"])
    export_model("model_11_green_school")


def build_12_waste_sorting():
    clear_scene()
    m = mats_palette()
    add_box("PlazaFloor", (0, 0, -0.05), (3.6, 2.4, 0.1), m["base_slab"])
    add_cyl("OrganicBin", (-1.05, 0, 0.52), 0.32, 0.98, m["green"])
    add_cyl("RecycleBin", (0.0, 0, 0.52), 0.32, 0.98, m["pvc_blue"])
    add_cyl("HazardousBin", (1.05, 0, 0.52), 0.32, 0.98, m["red_valve"])
    add_box("StormDrain", (0, 0.88, 0.04), (1.4, 0.38, 0.08), m["steel"])
    export_model("model_12_waste_sorting")


def build_13_natural_indicators():
    clear_scene()
    m = mats_palette()
    add_box("ChemBench", (0, 0, -0.05), (3.2, 2.0, 0.1), m["base_slab"])
    add_cyl("ExtractionFlask", (-1.05, 0, 0.48), 0.32, 0.88, m["purple_ind"])
    bpy.ops.mesh.primitive_cone_add(vertices=28, radius1=0.26, radius2=0.04, depth=0.45, location=(-0.15, 0, 0.82))
    finalize_obj(bpy.context.active_object, "FilterFunnel", m["glass"], bevel_width=0.01)
    add_box("TestTubeRack", (0.85, 0, 0.38), (1.15, 0.36, 0.68), m["steel"])
    for idx, hx in enumerate(((0.85, 0.15, 0.3), (0.48, 0.28, 0.62), (0.18, 0.45, 0.75), (0.2, 0.65, 0.45))):
        add_cyl(f"Tube_{idx}", (0.42 + idx * 0.28, 0, 0.52), 0.065, 0.58, make_pbr_mat(f"TCol_{idx}", (*hx, 0.82), 0.0, 0.15))
    export_model("model_13_natural_indicators")


def build_14_iot_water_sensors():
    clear_scene()
    m = mats_palette()
    add_box("StationChannel", (0, 0, 0.18), (2.8, 2.0, 0.36), m["water_clean"])
    add_cyl("MastPole", (0, -0.45, 1.05), 0.05, 1.9, m["steel"])
    add_box("ControlBox", (0, -0.35, 1.25), (0.58, 0.26, 0.48), m["wall_cream"])
    add_box("SolarPanel", (0, -0.42, 1.88), (0.95, 0.65, 0.06), m["solar"], rot=(math.radians(22), 0, 0))
    add_cyl("PhElectrode", (-0.48, 0.15, 0.55), 0.045, 0.78, m["pvc_blue"])
    add_cyl("TempProbe", (0.0, 0.15, 0.55), 0.035, 0.78, m["steel"])
    add_cyl("TurbiditySensor", (0.48, 0.15, 0.55), 0.055, 0.78, m["yellow_warn"])
    export_model("model_14_iot_water_sensors")


def build_15_floating_trash():
    clear_scene()
    m = mats_palette()
    add_box("RiverSurface", (0, 0, 0.08), (3.8, 3.0, 0.16), m["water_clean"])
    add_cyl("TwinPontoons", (-0.58, 0, 0.35), 0.18, 1.95, m["yellow_warn"], rot=(math.radians(90), 0, 0))
    add_cyl("TwinPontoonRight", (0.58, 0, 0.35), 0.18, 1.95, m["yellow_warn"], rot=(math.radians(90), 0, 0))
    add_box("GuideWings", (0, 1.15, 0.35), (1.85, 0.12, 0.28), m["pvc_blue"])
    add_box("ConveyorMesh", (0, 0.28, 0.52), (0.88, 0.95, 0.08), m["steel"], rot=(math.radians(-22), 0, 0))
    add_box("CollectionBasket", (0, -0.52, 0.48), (0.92, 0.72, 0.55), m["tank_teal"])
    add_box("SolarRoof", (0, -0.15, 1.18), (1.35, 1.25, 0.06), m["solar"])
    export_model("model_15_floating_trash")


def main():
    builders = [
        build_01_rainwater,
        build_02_filtration,
        build_03_drip_irrigation,
        build_04_ph_experiment,
        build_05_leak_detector,
        build_06_wastewater_plant,
        build_07_water_cycle,
        build_08_river_ecosystem,
        build_09_groundwater,
        build_10_eco_house,
        build_11_green_school,
        build_12_waste_sorting,
        build_13_natural_indicators,
        build_14_iot_water_sensors,
        build_15_floating_trash,
    ]
    for fn in builders:
        fn()
    print(f"[SUCCESS] Generated all {len(builders)} Blender 5.2 STEM models (.blend + .glb)!")


if __name__ == "__main__":
    main()
