# SPDX-License-Identifier: GPL-3.0-or-later
"""CreatureBridge: first-pass fish rigging, swimming and export checks."""
bl_info = {
    "name": "CreatureBridge",
    "author": "CreatureBridge contributors",
    "version": (0, 1, 0),
    "blender": (4, 3, 0),
    "location": "View3D > Sidebar > CreatureBridge",
    "category": "Animation",
}
import math
import bpy
from mathutils import Vector
from bpy.props import IntProperty, FloatProperty, BoolProperty
from bpy_extras.io_utils import ExportHelper

def select_only(objects, active):
    bpy.ops.object.select_all(action='DESELECT')
    for ob in objects:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = active

def make_rig(source, segments=6, nose_positive=True):
    """Duplicate an unrigged mesh; source remains entirely unchanged."""
    if source.type != 'MESH' or not source.data.vertices:
        raise ValueError("Select one non-empty mesh.")
    if source.modifiers or source.vertex_groups or source.data.shape_keys:
        raise ValueError("Use an unrigged mesh with applied modifiers; existing weights and shape keys are not modified.")
    verts = [source.matrix_world @ v.co for v in source.data.vertices]
    sign = 1 if nose_positive else -1
    along = [sign*v.x for v in verts]
    nose, tail = max(along), min(along)
    length = nose-tail
    if length < 1e-5:
        raise ValueError("Mesh must extend along X.")
    center_y = (max(v.y for v in verts)+min(v.y for v in verts))/2
    center_z = (max(v.z for v in verts)+min(v.z for v in verts))/2
    mesh = bpy.data.objects.new(source.name+"_CB", source.data.copy())
    bpy.context.collection.objects.link(mesh)
    mesh.data.transform(source.matrix_world)
    arm_data = bpy.data.armatures.new(source.name+"_Skeleton")
    arm = bpy.data.objects.new(source.name+"_Rig", arm_data)
    bpy.context.collection.objects.link(arm)
    arm.show_in_front = True
    select_only([arm], arm)
    bpy.ops.object.mode_set(mode='EDIT')
    names = []
    prev = None
    # Head stays mostly solid; progressive flex increases toward the tail.
    edges = [0, .27] + [.27+.73*i/(segments-1) for i in range(1,segments)]
    for i in range(segments):
        name = "CB_Head" if i==0 else f"CB_Spine_{i:02d}"
        bone = arm_data.edit_bones.new(name)
        bone.head = (sign*(nose-length*edges[i]), center_y, center_z)
        bone.tail = (sign*(nose-length*edges[i+1]), center_y, center_z)
        bone.align_roll(Vector((0,0,1)))
        if prev:
            bone.parent = prev
            bone.use_connect = True
        names.append(name)
        prev = bone
    bpy.ops.object.mode_set(mode='OBJECT')
    centers = [(edges[i]+edges[i+1])/2 for i in range(segments)]
    groups = [mesh.vertex_groups.new(name=n) for n in names]
    for v in mesh.data.vertices:
        t = (nose-sign*v.co.x)/length
        if t <= centers[0]:
            groups[0].add([v.index],1.0,'REPLACE')
        elif t >= centers[-1]:
            groups[-1].add([v.index],1.0,'REPLACE')
        else:
            j = next(i for i in range(segments-1) if centers[i]<=t<=centers[i+1])
            u = (t-centers[j])/(centers[j+1]-centers[j])
            u = u*u*(3-2*u)
            if 1-u>1e-7: groups[j].add([v.index],1-u,'REPLACE')
            if u>1e-7: groups[j+1].add([v.index],u,'REPLACE')
    mesh.parent=arm
    mod=mesh.modifiers.new("CreatureBridge Skin",'ARMATURE')
    mod.object=arm
    arm["creaturebridge_rig"]=True
    select_only([arm,mesh],arm)
    return arm,mesh

def swim(arm, seconds=1.2, degrees=12.0):
    if not arm.get("creaturebridge_rig"):
        raise ValueError("Select a CreatureBridge rig.")
    scene=bpy.context.scene
    frames=max(12,round(seconds*scene.render.fps/scene.render.fps_base))
    # A new action; an existing action is retained as an asset, not overwritten.
    arm.animation_data_create()
    if arm.animation_data.action: arm.animation_data.action.use_fake_user=True
    action=bpy.data.actions.new(arm.name+"_Swim")
    arm.animation_data.action=action
    action.use_fake_user=True
    bones=sorted(arm.pose.bones,key=lambda b:b.name)
    for frame in range(frames+1):
        phase=2*math.pi*frame/frames
        for i,b in enumerate(bones):
            b.rotation_mode='XYZ'
            gain=(i/(len(bones)-1))**1.4 if len(bones)>1 else 0
            b.rotation_euler=(0,0,math.radians(degrees)*gain*math.sin(phase-i*.65))
            b.keyframe_insert(data_path="rotation_euler",frame=frame+1,group=b.name)
    scene.frame_start=1
    scene.frame_end=frames # duplicate endpoint is just outside playback
    scene.frame_set(1)
    return action

def rig_meshes(arm):
    return [o for o in bpy.context.scene.objects if o.type=='MESH' and
          any(m.type=='ARMATURE' and m.object==arm for m in o.modifiers)]

def validate(arm):
    """Check common skinning/export issues, not a Roblox compliance guarantee."""
    errors=[]; warnings=[]
    meshes=rig_meshes(arm)
    if not meshes: errors.append("No rigged mesh linked to armature.")
    names={b.name for b in arm.data.bones if b.use_deform}
    for m in meshes:
        indexes={g.index for g in m.vertex_groups if g.name in names}
        bad=too_many=0
        for v in m.data.vertices:
            ws=[g.weight for g in v.groups if g.group in indexes and g.weight>1e-7]
            bad += int(abs(sum(ws)-1.0)>1e-4)
            too_many += int(len(ws)>4)
        if bad: errors.append(f"{m.name}: {bad} vertices have unnormalized or missing weights.")
        if too_many: errors.append(f"{m.name}: {too_many} vertices exceed four bone influences.")
        if any(abs(x-1)>1e-5 for x in m.scale): warnings.append(f"{m.name}: non-unit object scale.")
        m.data.calc_loop_triangles()
        if len(m.data.loop_triangles)>10000: warnings.append(f"{m.name}: >10,000 triangles; review budget.")
        if not m.data.materials: warnings.append(f"{m.name}: no material.")
    if not arm.animation_data or not arm.animation_data.action: warnings.append("No active animation.")
    if any(abs(x-1)>1e-5 for x in arm.scale): warnings.append("Non-unit armature scale.")
    return errors,warnings

class CB_OT_rig(bpy.types.Operator):
    bl_idname="creaturebridge.rig"
    bl_label="Create Fish Rig (Copy)"
    bl_options={'REGISTER','UNDO'}
    segments:IntProperty(name="Bones",default=6,min=3,max=12)
    nose_positive:BoolProperty(name="Nose toward +X",default=True)
    def execute(self,context):
        try: make_rig(context.object,self.segments,self.nose_positive)
        except (ValueError,AttributeError) as e: self.report({'ERROR'},str(e)); return {'CANCELLED'}
        return {'FINISHED'}

class CB_OT_swim(bpy.types.Operator):
    bl_idname="creaturebridge.swim"
    bl_label="Create Swim Loop"
    bl_options={'REGISTER','UNDO'}
    seconds:FloatProperty(name="Seconds",default=1.2,min=.3,max=6)
    degrees:FloatProperty(name="Tail sway (degrees)",default=12,min=1,max=35)
    def execute(self,context):
        try: swim(context.object,self.seconds,self.degrees)
        except (ValueError,AttributeError) as e: self.report({'ERROR'},str(e)); return {'CANCELLED'}
        return {'FINISHED'}

class CB_OT_validate(bpy.types.Operator):
    bl_idname="creaturebridge.validate"
    bl_label="Check Selected Rig"
    def execute(self,context):
        arm=context.object
        if not arm or arm.type!='ARMATURE': self.report({'ERROR'},"Select rig.");return {'CANCELLED'}
        errors,warnings=validate(arm)
        for msg in errors+warnings: self.report({'WARNING' if msg in warnings else 'ERROR'},msg)
        if not errors: self.report({'INFO'},f"Skinning checks passed; {len(warnings)} warnings.")
        return {'CANCELLED'} if errors else {'FINISHED'}

class CB_OT_export(bpy.types.Operator,ExportHelper):
    bl_idname="creaturebridge.export"
    bl_label="Export Rig + Active Swim FBX"
    filename_ext=".fbx"
    def execute(self,context):
        arm=context.object
        if not arm or arm.type!='ARMATURE': self.report({'ERROR'},"Select rig."); return {'CANCELLED'}
        errors,warnings=validate(arm)
        if errors: self.report({'ERROR'},"; ".join(errors)); return {'CANCELLED'}
        select_only([arm]+rig_meshes(arm),arm)
        bpy.ops.export_scene.fbx(filepath=self.filepath,use_selection=True,object_types={'ARMATURE','MESH'},
          add_leaf_bones=False,bake_anim=True,bake_anim_use_nla_strips=False,bake_anim_use_all_actions=False,
          bake_anim_simplify_factor=0,path_mode='COPY',embed_textures=True)
        return {'FINISHED'}

class CB_PT_panel(bpy.types.Panel):
    bl_label="CreatureBridge"
    bl_idname="CB_PT_panel"
    bl_space_type='VIEW_3D'
    bl_region_type='UI'
    bl_category="CreatureBridge"
    def draw(self,context):
        col=self.layout.column()
        col.label(text="Fish aligned along X")
        col.operator("creaturebridge.rig")
        col.operator("creaturebridge.swim")
        col.operator("creaturebridge.validate")
        col.operator("creaturebridge.export")

classes=(CB_OT_rig,CB_OT_swim,CB_OT_validate,CB_OT_export,CB_PT_panel)
def register():
    for c in classes: bpy.utils.register_class(c)
def unregister():
    for c in reversed(classes): bpy.utils.unregister_class(c)
if __name__=="__main__":register()
