"""storykit — procedural Blender props for story-motion. No startup or scene mutations."""
from .surfaces import finish, PRESETS
from .parts import ring, disk, lathe, socket_screw, gear, box, gear_angles, validate_mesh_pair
from .lighting import rig, RIGS

MODELS = {"compass":"航海罗盘", "drive":"双齿轮传动", "rotor":"环形涡轮", "bamboo":"展开竹简"}
LEVELS = ("draft","standard","hero")


def palette(detail="hero"):
    """Construct once per scene. Pass the mapping to build() for material reuse."""
    m={k:finish(k,detail=detail) for k in PRESETS}
    for key,style,col,density in [
      ('bamboo','walnut','d39a53',1.55), ('cord','paper','e2bd84',1.6),
      ('silk','enamel','104846',1.25), ('graphite','steel','485364',1.0)]:
        m[key]=finish(style,tint=col,scale=density,detail=detail,name='Story · '+key)
    return m


def build(key, collection, *, detail="hero", materials=None):
    """Populate a caller-owned collection. Return the local origin object."""
    if detail not in LEVELS or key not in MODELS:
        raise ValueError(f"Choose from {tuple(MODELS)} and {LEVELS}")
    if key=='bamboo':
        from .bamboo import bamboo as create
    else:
        from .instruments import compass, drive, rotor
        create={"drive":drive,"compass":compass,"rotor":rotor}[key]
    root=create(collection,materials if materials is not None else palette(detail),detail)
    root["story_model"]=key
    root["story_detail"]=detail
    return root
