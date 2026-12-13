"""Object-locked procedural finishes for Blender 5.2. No UVs, external maps or scene edits.

Example: bolt.data.materials.append(finish("brass", seed=4, detail="hero"))
For a mesh 4 BU across use scale=.25 for the same relative grain as a 1 BU prop.
Lay wood fibres and brushing along local X. Apply non-uniform scale first.
Reuse a material across parts for consistent finish, vary seed between separate boards.
"""
import math
import random
import re

import bpy


PRESETS = {
    "walnut": "胡桃木", "brass": "拉丝黄铜", "steel": "精磨钢", "lacquer": "朱漆",
    "paper": "纤维纸", "ceramic": "青釉", "rubber": "深色橡胶", "enamel": "深蓝珐琅",
}
# sRGB, metal, roughness, clear coat, colour variation, roughness spread, relief in BU
_SPEC = {
    "walnut":  ("92522e", 0, .395, .16, .53, .170, .0028),
    "brass":   ("f5bc69", 1, .315, .00, .095, .074, .00052),
    "steel":   ("bdc9d3", 1, .272, .00, .06, .062, .00039),
    "lacquer": ("b72110", 0, .259, .62, .19, .072, .00085),
    "paper":   ("ebd7ad", 0, .774, .00, .16, .120, .0022),
    "ceramic": ("5eaca2", 0, .311, .43, .32, .111, .00135),
    "rubber":  ("222631", 0, .573, .00, .18, .145, .00155),
    "enamel":  ("0c4073", 0, .242, .55, .31, .082, .0008),
}


def _linear(hex_code):
    if not isinstance(hex_code, str) or not re.fullmatch(r"#?[0-9a-fA-F]{6}", hex_code):
        raise ValueError("tint must be a six-digit sRGB colour, e.g. #995522")
    def decode(c):
        c /= 255
        return c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
    return tuple(decode(c) for c in bytes.fromhex(hex_code.lstrip("#")))


def finish(kind, *, name=None, tint=None, scale=1.0, detail="hero", seed=0):
    """New editable material. hero adds microstructure, standard keeps meso relief, draft uses colour only."""
    if kind not in PRESETS:
        raise ValueError(f"Unknown finish {kind!r}. Choose from {tuple(PRESETS)}")
    if detail not in ("hero", "standard", "draft"):
        raise ValueError("detail must be hero, standard or draft")
    if not isinstance(scale, (float, int)) or not math.isfinite(scale) or scale <= 0:
        raise ValueError("scale must be finite and positive")
    if type(seed) is not int:
        raise ValueError("Use a fixed integer seed")
    swatch, metal, rough, coat, contrast, spread, height = _SPEC[kind]
    colour = _linear(swatch if tint is None else tint)
    mat = bpy.data.materials.new(name or "Story · " + PRESETS[kind])
    if not mat.node_tree:
        mat.use_nodes = True
    mat.diffuse_color = (*colour, 1)
    mat.metallic = metal
    mat.roughness = rough
    mat["story_finish"] = kind
    mat["story_detail"] = detail
    tree = mat.node_tree
    tree.nodes.clear()

    def node(code, label, x, y, width=182):
        n = tree.nodes.new("ShaderNode" + code)
        n.label = n.name = label
        n.location = (x, y)
        n.width = width
        return n

    def feed(src, n, key):
        if isinstance(src, bpy.types.NodeSocket):
            tree.links.new(src, n.inputs[key])
        else:
            n.inputs[key].default_value = src

    bs = node("BsdfPrincipled", PRESETS[kind], 970, 370, 258)
    feed(bs.outputs[0], node("OutputMaterial", "表面输出", 1300, 370), "Surface")
    feed(metal, bs, "Metallic")
    feed(rough, bs, "Roughness")
    if coat:
        feed(coat, bs, "Coat Weight")
        feed({"lacquer": .125, "enamel": .144, "ceramic": .161, "walnut": .26}[kind], bs, "Coat Roughness")
    if kind == "paper":
        feed(.09, bs, "Sheen Weight")
    if kind == "rubber":
        feed(1.48, bs, "IOR")

    xyz = node("TexCoord", "局部坐标", -1440, 370)
    freq = node("VectorMath", "纹理密度", -1210, 370)
    freq.operation = "SCALE"
    feed(xyz.outputs["Object"], freq, 0)
    feed(scale, freq, "Scale")
    offset = node("VectorMath", "固定取样位置", -980, 370)
    offset.operation = "ADD"
    feed(freq.outputs[0], offset, 0)
    rng = random.Random(seed)
    # Keep the pith off centre and well outside the hero face.
    feed((rng.uniform(-2, 2), rng.uniform(.38, 1.2), rng.uniform(.8, 1.5)), offset, 1)
    pos = offset.outputs[0]

    def axes(stretch, y):
        vec = node("VectorMath", "纹理方向", -735, y)
        vec.operation = "MULTIPLY"
        feed(pos, vec, 0)
        feed(stretch, vec, 1)
        return vec.outputs[0]

    def noise(label, y, scale, stretch=(1, 1, 1), octaves=2.5, warp=.1):
        n = node("TexNoise", label, -490, y, 201)
        feed(axes(stretch, y), n, "Vector")
        feed(scale, n, "Scale")
        feed(octaves, n, "Detail")
        feed(.54, n, "Roughness")
        feed(warp, n, "Distortion")
        return n.outputs["Fac"]

    def combine(a, b, ratio, y, label):
        mix = node("MixRGB", label, -174, y, 180)
        feed(ratio, mix, 0)
        feed(a, mix, 1)
        feed(b, mix, 2)
        return mix.outputs[0]

    hero = detail == "hero"
    if kind == "walnut":
        wave = node("TexWave", "年轮剖面", -490, 420, 201)
        wave.wave_type = "RINGS"
        wave.rings_direction = "X"
        feed(axes((.20, 1., 1.12), 420), wave, "Vector")
        for field, value in (("Scale", 2.55), ("Distortion", 4.6), ("Detail", 3.8), ("Detail Scale", .75)):
            feed(value, wave, field)
        grain = noise("沿纹深浅", -125, 9, (.18, 2.8, 2.45), warp=.25)
        field = combine(grain, wave.outputs["Fac"], .162, 315, "深浅年轮")
        if hero:
            grain = noise("导管纤维", -660, 51, (.14, 3.2, 2.75), 1.75, .06)
    elif metal:
        field = noise("金属底色", 420, 4.7, (.61, 1.45, 1.45))
        grain = noise("精细拉丝", -125, 155 if hero else 64, (.021, 1, 1), 1.25, .018)
        # Object X transformed into world space keeps the brushing attached to the part.
        tangent = node("VectorTransform", "拉丝切向", 528, -719)
        tangent.vector_type = "VECTOR"
        tangent.convert_from = "OBJECT"
        tangent.convert_to = "WORLD"
        feed((1, 0, 0), tangent, "Vector")
        feed(tangent.outputs[0], bs, "Tangent")
        feed(.52 if kind == "brass" else .38, bs, "Anisotropic")
    elif kind == "paper":
        field = noise("纸浆深浅", 420, 9, (1, .81, 1.2), 4, .28)
        grain = noise("长纤维", -125, 52, (.38, 1.7, 1.55), 2, .28)
        if hero:
            cross = noise("交错纤维", -660, 79, (1.65, .32, 1.37), 1.5, .21)
            grain = combine(grain, cross, .38, -308, "纤维交织")
    else:
        bands = {
            "lacquer": ("漆层深浅", 5.7, (.52, 1.55, 1), "漆面微波", 78),
            "ceramic": ("釉色晕染", 4.9, (1.2, 1.2, .67), "釉下细粒", 68),
            "enamel": ("珐琅层次", 4.1, (1, 1, 1), "玻璃质微孔", 92),
            "rubber": ("模压纹理", 14, (1, 1, 1), "磨砂细点", 144),
        }
        label, density, direction, micro, fine = bands[kind]
        field = noise(label, 420, density, direction, 3.5, .37)
        grain = noise(micro, -125, fine if hero else fine * .39, octaves=1.6)

    if detail != "draft":
        layer = node("MixRGB", "微纹比例", 80, 125)
        feed(.31 if kind in ("walnut", "paper") else .14, layer, 0)
        feed(field, layer, 1)
        feed(grain, layer, 2)
        field = layer.outputs[0]
        gloss = node("MapRange", "局部粗糙度", 476, 31, 214)
        for key, value in (("Value", grain), ("From Min", .29), ("From Max", .71),
                           ("To Min", rough + spread / 2), ("To Max", rough - spread / 2)):
            feed(value, gloss, key)
        feed(gloss.outputs["Result"], bs, "Roughness")
        bump = node("Bump", "表面微起伏", 476, -395, 214)
        feed(.145 if metal else .32, bump, "Strength")
        feed(height / scale, bump, "Distance")
        feed(grain, bump, "Height")
        feed(bump.outputs["Normal"], bs, "Normal")
        if coat and kind != "walnut":
            feed(bump.outputs["Normal"], bs, "Coat Normal")
    else:
        # Remove unused fine layers in the fast shader.
        for n in list(tree.nodes):
            if n.location.y < 0 and n.bl_idname in ("ShaderNodeTexNoise", "ShaderNodeVectorMath") and not n.outputs[0].is_linked:
                tree.nodes.remove(n)

    ramp = node("ValToRGB", "色泽层次", 476, 420, 266)
    feed(field, ramp, "Fac")
    for point, at, factor in zip(ramp.color_ramp.elements, (.30, .70), (1-contrast, 1+contrast)):
        point.position = at
        point.color = (*[min(1., x * factor) for x in colour], 1)
    feed(ramp.outputs[0], bs, "Base Color")
    for n in tree.nodes:
        n.select = False
    tree.nodes.active = bs
    return mat
