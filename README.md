# CreatureBridge

An experimental, open-source Blender add-on for preparing animated fish and other elongated creatures for Roblox Studio. It solves a common problem: a great-looking static fish should not have to slide rigidly through an aquarium.

## Version 0.1

- Generate a first-pass spine/tail skeleton and smooth, normalized skin weights on a **duplicate** of a selected mesh, leaving the original intact.
- Generate a looping, adjustable body/tail swim animation using Blender keyframes.
- Validate vertex weights, bone influence counts, scales, material presence, and a basic triangle-budget warning.
- Export the selected rig and mesh with its active animation to FBX.

## Install and use (Blender 4.3)

1. Download `creaturebridge.py`.
2. In Blender, open Edit > Preferences > Add-ons > Install from Disk, select the Python file, and enable CreatureBridge.
3. In Object Mode, select one unrigged mesh aligned along the X axis, with Z up. Apply non-armature modifiers before using the tool. The nose may face either +X or -X (configure before creating the rig using the operator's Adjust Last Operation panel).
4. Open the 3D Viewport sidebar (N), select **CreatureBridge**, and click **Create Fish Rig (Copy)**. Hide the untouched original if needed.
5. With the new armature active, click **Create Swim Loop**. Adjust duration and tail sway using the operator panel; play the timeline.
6. **Check Selected Rig**, then **Export Rig + Active Swim FBX**. Inspect any warnings before exporting.
7. In Roblox Studio, use its 3D importer; verify the model's scale, skinning and material appearance, and import the animation through the Animation Editor if needed. Animation publishing and game integration are not automated by this tool.

This is a starter rig for straight, lengthwise fish. It does **not** automatically rig individual fins, complex curled creatures, articulated rays, or pre-existing armatures. It does not alter or generate art assets, set Roblox permissions, or guarantee Roblox import compliance. Blender shaders may require baking to texture maps. Review and hand-correct weights and animation when necessary.

## Development

In the repository root:

```sh
blender -b -t 2 --python-exit-code 1 --python tests/smoke.py
```

The smoke test checks nondestructive duplication, six bones, normalized weights, actual mesh deformation, and FBX export/reimport with an animation. Tested in Blender 4.3.2; **not yet verified in Roblox Studio**.

## Roadmap

- Optional fin/tentacle bones and manual centerline curves for non-straight creatures.
- Export reports for material/texture portability and missing assets.
- Roblox Studio import comparison and sample animation controller.
- Additional community-contributed species rigs and regression tests.

Please file reproducible issues with a minimal, shareable test mesh and your Blender/Studio versions. Do not upload your private game models or credentials.

## References

- [Roblox rigging and skinning](https://create.roblox.com/docs/art/modeling/rigging)
- [Roblox export settings](https://create.roblox.com/docs/art/modeling/export-requirements)
- [Blender FBX operator](https://docs.blender.org/api/4.5/bpy.ops.export_scene.html)

Not affiliated with Roblox or Blender. Licensed under GPL-3.0-or-later.
