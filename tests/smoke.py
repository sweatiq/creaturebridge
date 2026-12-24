# SPDX-License-Identifier: GPL-3.0-or-later
import sys, pathlib, tempfile, math
import bpy
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import creaturebridge as cb
bpy.ops.wm.read_factory_settings(use_empty=True)
cb.register()
bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16)
src=bpy.context.object
src.scale=(2,.5,.6)
src.name="DemoFish"
src.data.materials.append(bpy.data.materials.new("DemoBlue"))
arm,mesh=cb.make_rig(src,6)
assert src.parent is None and not src.modifiers and len(src.vertex_groups)==0
assert len(arm.data.bones)==6 and len(mesh.vertex_groups)==6
cb.swim(arm,1.2,12)
assert cb.validate(arm)==([],[]),cb.validate(arm)
def coords():
    ob=mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
    return [v.co.copy() for v in ob.data.vertices]
bpy.context.scene.frame_set(1); a=coords()
bpy.context.scene.frame_set(8); b=coords()
assert max((x-y).length for x,y in zip(a,b))>.01
with tempfile.TemporaryDirectory() as d:
    fp=str(pathlib.Path(d)/"fish.fbx")
    assert bpy.ops.creaturebridge.export(filepath=fp)=={'FINISHED'}
    assert pathlib.Path(fp).stat().st_size>1000
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=fp)
    rigs=[o for o in bpy.context.scene.objects if o.type=='ARMATURE']
    assert len(rigs)==1 and len(rigs[0].data.bones)==6
    assert rigs[0].animation_data and rigs[0].animation_data.action
    assert any(m.type=='ARMATURE' for o in bpy.context.scene.objects if o.type=='MESH' for m in o.modifiers)
print("CreatureBridge smoke test passed (rig, weights, deformation, FBX reimport).")
