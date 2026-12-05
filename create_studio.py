"""Build a reusable lighting and camera setup around a collection in an open .blend."""

import argparse
import math
import os
from pathlib import Path
import sys
import tempfile

import bpy
from mathutils import Vector


UP = Vector((0, 0, 1))
FRONT_AXES = {
    "+X": (1, 0, 0),
    "-X": (-1, 0, 0),
    "+Y": (0, 1, 0),
    "-Y": (0, -1, 0),
}


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--subject", required=True, help="Collection name in the active scene")
    parser.add_argument("--front", choices=FRONT_AXES, default="+Y", help="Front direction in world space")
    parser.add_argument("--output", required=True, type=Path, help="Path to a new .blend file")
    args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    return parser.parse_args(args)


def collection_tree(collection):
    yield collection
    for child in collection.children:
        yield from collection_tree(child)


def renderable_objects(collection):
    if collection.hide_render:
        return
    yield from (obj for obj in collection.objects if not obj.hide_render)
    for child in collection.children:
        yield from renderable_objects(child)


def subject_bounds(objects):
    layers = bpy.context.view_layer
    depsgraph = bpy.context.evaluated_depsgraph_get()
    bounds = []
    for obj in objects:
        if obj.type != "MESH" or layers.objects.get(obj.name) is None:
            continue
        evaluated = obj.evaluated_get(depsgraph)
        if len(evaluated.data.vertices) == 0:
            continue
        bounds.extend(evaluated.matrix_world @ Vector(corner) for corner in evaluated.bound_box)

    if not bounds:
        raise ValueError("The subject collection needs at least one non-empty renderable mesh.")
    if not all(math.isfinite(component) for point in bounds for component in point):
        raise ValueError("The subject mesh bounds contain non-finite coordinates.")
    lower = Vector(tuple(min(point[axis] for point in bounds) for axis in range(3)))
    upper = Vector(tuple(max(point[axis] for point in bounds) for axis in range(3)))
    if max(upper - lower) <= 0:
        raise ValueError("The subject bounds must have a non-zero size.")
    return lower, upper


def add_cyclorama(rig, center, floor_z, span):
    """Build an inward-facing circular sweep that works for front and rear cameras."""
    segments = 64
    arc_steps = 8
    base_radius = span * 4
    radius = span * 1.5
    profile = [
        (base_radius + radius * math.sin(angle), radius * (1 - math.cos(angle)))
        for angle in (math.pi * step / (2 * arc_steps) for step in range(arc_steps + 1))
    ]
    profile.append((base_radius + radius, span * 6))

    vertices = [
        (center.x + r * math.cos(angle), center.y + r * math.sin(angle), floor_z + z)
        for r, z in profile
        for angle in (2 * math.pi * index / segments for index in range(segments))
    ]
    faces = [tuple(range(segments))]
    for ring in range(len(profile) - 1):
        inner = ring * segments
        outer = inner + segments
        for index in range(segments):
            following = (index + 1) % segments
            faces.append((inner + index, outer + index, outer + following, inner + following))

    mesh = bpy.data.meshes.new("Studio Cyclorama")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    for face in mesh.polygons:
        face.use_smooth = True

    floor = bpy.data.objects.new("Studio Cyclorama", mesh)
    rig.objects.link(floor)
    material = bpy.data.materials.new("Neutral Studio Surface")
    material.use_nodes = True
    material_tree = material.node_tree
    material_tree.nodes.clear()
    surface = material_tree.nodes.new("ShaderNodeBsdfPrincipled")
    output = material_tree.nodes.new("ShaderNodeOutputMaterial")
    material_tree.links.new(surface.outputs["BSDF"], output.inputs["Surface"])
    surface.inputs["Base Color"].default_value = (0.065, 0.07, 0.08, 1)
    surface.inputs["Roughness"].default_value = 0.55
    mesh.materials.append(material)


def add_area(rig, name, center, offset, size, energy, color, span):
    data = bpy.data.lights.new(name, type="AREA")
    data.shape = "RECTANGLE"
    data.size = size[0] * span
    data.size_y = size[1] * span
    data.energy = energy * (span / 4.5) ** 2
    data.color = color
    light = bpy.data.objects.new(name, data)
    rig.objects.link(light)
    light.location = center + offset * span
    light.rotation_euler = (center - light.location).to_track_quat("-Z", "Y").to_euler()


def add_camera(rig, name, lower, upper, center, direction, aspect, span):
    data = bpy.data.cameras.new(name)
    data.lens = 55
    data.sensor_fit = "HORIZONTAL"
    data.clip_start = span / 1000
    data.clip_end = span * 30
    camera = bpy.data.objects.new(name, data)
    rig.objects.link(camera)

    direction = direction.normalized()
    rotation = (-direction).to_track_quat("-Z", "Y")
    right = rotation @ Vector((1, 0, 0))
    up = rotation @ Vector((0, 1, 0))
    horizontal_tan = data.sensor_width / (2 * data.lens)
    vertical_tan = horizontal_tan / aspect
    corners = [Vector((x, y, z)) - center for x in (lower.x, upper.x)
               for y in (lower.y, upper.y) for z in (lower.z, upper.z)]
    distance = max(
        corner.dot(direction)
        + 1.23 * max(abs(corner.dot(right)) / horizontal_tan, abs(corner.dot(up)) / vertical_tan)
        for corner in corners
    )
    camera.location = center + direction * max(distance, span * 1.4)
    camera.rotation_euler = rotation.to_euler()
    return camera


def build_studio(source, subject, objects, front):
    studio = bpy.data.scenes.new("Automotive Studio")
    studio.collection.children.link(subject)
    rig = bpy.data.collections.new("Studio Rig")
    studio.collection.children.link(rig)

    studio.unit_settings.system = source.unit_settings.system
    studio.unit_settings.scale_length = source.unit_settings.scale_length
    bpy.context.window.scene = studio
    studio.frame_set(source.frame_current, subframe=source.frame_subframe)

    lower, upper = subject_bounds(objects)
    center = (lower + upper) * 0.5
    span = max(upper - lower)
    right = front.cross(UP)
    studio.render.engine = "CYCLES"
    studio.cycles.samples = 32
    studio.cycles.use_denoising = True
    studio.render.resolution_x = 1920
    studio.render.resolution_y = 1080
    studio.render.resolution_percentage = 100
    studio.render.image_settings.file_format = "PNG"
    studio.world = bpy.data.worlds.new("Studio Ambient")
    studio.world.use_nodes = True
    world_tree = studio.world.node_tree
    world_tree.nodes.clear()
    background = world_tree.nodes.new("ShaderNodeBackground")
    output = world_tree.nodes.new("ShaderNodeOutputWorld")
    world_tree.links.new(background.outputs["Background"], output.inputs["Surface"])
    background.inputs["Color"].default_value = (0.16, 0.2, 0.26, 1)
    background.inputs["Strength"].default_value = 0.3

    add_cyclorama(rig, center, lower.z - span * 0.0001, span)
    add_area(rig, "Studio Key", center, front * 0.48 - right * 0.5 + UP * 0.7,
             (1.05, 0.38), 2350, (1, 0.91, 0.82), span)
    add_area(rig, "Studio Fill", center, front * 0.1 + right * 0.65 + UP * 0.36,
             (0.68, 0.54), 850, (0.8, 0.9, 1), span)
    add_area(rig, "Studio Rim", center, -front * 0.66 + right * 0.12 + UP * 0.61,
             (0.92, 0.28), 2100, (0.9, 0.93, 1), span)

    aspect = studio.render.resolution_x / studio.render.resolution_y
    studio.camera = add_camera(rig, "Studio Front 3Q", lower, upper, center,
                               front + right * 0.96 + UP * 0.42, aspect, span)
    add_camera(rig, "Studio Rear 3Q", lower, upper, center,
               -front + right * 0.96 + UP * 0.34, aspect, span)
    return studio


def save_without_overwriting(output):
    descriptor, name = tempfile.mkstemp(prefix=".automotive-studio-", suffix=".blend", dir=output.parent)
    os.close(descriptor)
    temporary = Path(name)
    preferences = bpy.context.preferences.filepaths
    previous_backups = preferences.save_version
    try:
        preferences.save_version = 0
        # The staging file is in the destination directory so relative asset paths remain valid.
        bpy.ops.wm.save_as_mainfile(filepath=str(temporary), check_existing=False, relative_remap=True, copy=True)
        if os.name == "nt":
            os.rename(temporary, output)
        else:
            os.link(temporary, output)
    finally:
        preferences.save_version = previous_backups
        temporary.unlink(missing_ok=True)


def main():
    args = parse_args()
    if not bpy.data.filepath or Path(bpy.data.filepath).suffix.lower() != ".blend":
        raise ValueError("Open the input .blend before running this script.")

    output = args.output.resolve()
    if output.suffix.lower() != ".blend":
        raise ValueError("--output must end in .blend.")
    if not output.parent.is_dir():
        raise ValueError("The output directory must already exist.")
    if output.exists():
        raise FileExistsError(f"Output already exists: {output}")

    source = bpy.context.scene
    subject = next((collection for collection in collection_tree(source.collection)
                    if collection.name == args.subject and collection != source.collection), None)
    if subject is None:
        raise ValueError(f"No child collection named {args.subject!r} is linked into the active scene.")
    objects = set(renderable_objects(subject))
    if any(obj.type == "LIGHT" for obj in objects):
        raise ValueError("Choose a collection that contains the subject without its studio lights.")

    studio = build_studio(source, subject, objects, Vector(FRONT_AXES[args.front]))
    save_without_overwriting(output)
    print(f"Studio created: {studio.name} ({output})")


if __name__ == "__main__":
    main()
