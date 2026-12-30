"""Model Roger's current room from his phone video, tidied, with build-room.py's helpers.

Run from the repository root to write site/assets/room/current.glb:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python scripts/build-current-room.py
Add "-- OUTPUT_DIR" to render preview pictures there instead.

Metres, estimated from the video. x runs left to right and y toward the window, seen from the entry.
"""
import bpy
import importlib.util
import math
import sys
from mathutils import Matrix, Vector, noise
from pathlib import Path

spec = importlib.util.spec_from_file_location("build_room", Path(__file__).with_name("build-room.py"))
room = importlib.util.module_from_spec(spec)
spec.loader.exec_module(room)
box, tube, soft_box, material, pictured = room.box, room.tube, room.soft_box, room.material, room.pictured

WIDTH, DEPTH, HEIGHT = 3.05, 3.6, 2.6
NOOK, CLOSET_END = -.65, 2.33                   # the fridge and lamp stand past the closet
HALL, HALL_END = 1.84, -1.4                     # the entry, right of the dresser wall
WINDOW = (.08, 1.33)
DRESSER_TOP, DESK_TOP = .78, .76
room.DEPTH, room.SILL, room.HEAD = DEPTH, .74, 2.24


def move(objects, matrix):
    for obj in objects:
        obj.data.transform(matrix)
        if matrix.determinant() < 0:                # a mirror turns faces inside out
            obj.data.flip_normals()


def cord(group, name, points, radius, mat, closed=False, smooth=True):
    """A tube along a path: a cable or strap, or a closed ring with clean corners."""
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions, curve.bevel_depth, curve.bevel_resolution, curve.resolution_u = "3D", radius, 2, 6
    curve.use_fill_caps = True
    spline = curve.splines.new("NURBS" if smooth else "POLY")
    spline.points.add(len(points) - 1)
    for point, at in zip(spline.points, points):
        point.co = (*at, 1)
    spline.use_cyclic_u = closed
    if smooth:
        spline.order_u, spline.use_endpoint_u = 3, not closed
    source = bpy.data.objects.new(name, curve)
    mesh = bpy.data.meshes.new_from_object(source)
    bpy.data.objects.remove(source)
    mesh.materials.clear()
    return room.add(group, name, mesh, mat, smooth=True)


def loop(group, name, points, radius, mat):
    return cord(group, name, points, radius, mat, closed=True, smooth=False)


def rounded(width, height, power, count=28):
    """Points round a rounded rectangle; squarer as power rises."""
    curve = lambda v: math.copysign(abs(v) ** (2 / power), v)
    turns = [2 * math.pi * i / count for i in range(count)]
    return [(width / 2 * curve(math.cos(a)), height / 2 * curve(math.sin(a))) for a in turns]


def sheet(group, name, points, mat):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points, [], [tuple(range(len(points)))])
    return room.add(group, name, mesh, mat)


def calculate(nodes, links, operation, *values, kind="Math", output=0):
    """One maths node; each value is a number, a vector or another node's output."""
    node = nodes.new(f"ShaderNode{kind}")
    node.operation = operation
    for socket, value in zip(node.inputs, values):
        if isinstance(value, bpy.types.NodeSocket):
            links.new(value, socket)
        else:
            socket.default_value = value
    return node.outputs[output]


def add_bump(mat, height, strength, distance):
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    relief = nodes.new("ShaderNodeBump")
    relief.inputs["Strength"].default_value, relief.inputs["Distance"].default_value = strength, distance
    links.new(height, relief.inputs["Height"])
    links.new(relief.outputs["Normal"], next(n for n in nodes if n.type == "BSDF_PRINCIPLED").inputs["Normal"])


def planks():
    """Dark wood-look flooring with grain, laid toward the window."""
    mat = material("Floor_Planks", "4B4440", .42)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    coords, mapping, brick, stretch, grain = (nodes.new(f"ShaderNode{n}") for n in
                                              ("TexCoord", "Mapping", "TexBrick", "Mapping", "TexNoise"))
    mapping.inputs["Rotation"].default_value = (0, 0, math.pi / 2)
    for name, value in (("Scale", 1), ("Brick Width", 1.2), ("Row Height", .15), ("Mortar Size", .0015)):
        brick.inputs[name].default_value = value
    for name, colour in (("Color1", "5C534D"), ("Color2", "423B37"), ("Mortar", "1E1B19")):
        brick.inputs[name].default_value = room.linear(colour)
    stretch.inputs["Scale"].default_value = (55, 2.2, 1)
    grain.inputs["Scale"].default_value, grain.inputs["Detail"].default_value = 1, 8
    links.new(coords.outputs["Object"], mapping.inputs["Vector"])
    links.new(coords.outputs["Object"], stretch.inputs["Vector"])
    links.new(mapping.outputs["Vector"], brick.inputs["Vector"])
    links.new(stretch.outputs["Vector"], grain.inputs["Vector"])
    streak = next(o for o in grain.outputs if o.type == "VALUE")
    shade = calculate(nodes, links, "ADD", calculate(nodes, links, "MULTIPLY", streak, 1.3), .35)
    tinted = nodes.new("ShaderNodeVectorMath")
    tinted.operation = "SCALE"
    links.new(brick.outputs["Color"], tinted.inputs[0])
    links.new(shade, tinted.inputs["Scale"])
    links.new(tinted.outputs[0], shader.inputs["Base Color"])
    add_bump(mat, streak, .25, .002)
    return mat


def quilted(name, dark, light, spacing=.30):
    """Puffed diamonds with stitched seams between them, plus loose creases."""
    mat = room.textured(name, dark, light, (300, 300, 300), .95, detail=2)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    where = next(n for n in nodes if n.type == "TEX_COORD").outputs["Object"]
    puffs = []
    for way in ((1, 1, 1.4), (1, -1, .6)):          # the z part carries the seams down the sides
        along = calculate(nodes, links, "DOT_PRODUCT", where, tuple(c * math.pi / spacing for c in way), kind="VectorMath", output="Value")
        ridge = calculate(nodes, links, "ABSOLUTE", calculate(nodes, links, "SINE", along))
        puffs.append(calculate(nodes, links, "POWER", ridge, .35))
    crease = nodes.new("ShaderNodeTexNoise")
    crease.inputs["Scale"].default_value, crease.inputs["Detail"].default_value = 7, 3
    links.new(where, crease.inputs["Vector"])
    loose = calculate(nodes, links, "MULTIPLY", next(o for o in crease.outputs if o.type == "VALUE"), .9)
    add_bump(mat, calculate(nodes, links, "ADD", calculate(nodes, links, "MULTIPLY", *puffs), loose), .75, .022)
    return mat


def build_shell():
    wall = room.textured("Wall_Warm_White", "DEDAD1", "DEDAD1", (110, 110, 110), .9, bump=.10, detail=3)
    white = material("White_Paint", "F1F1EF", .5)
    metal = material("Handles", "B9BABC", .3)
    corners = [(0, 0), (HALL, 0), (HALL, HALL_END), (WIDTH, HALL_END), (WIDTH, DEPTH),
               (NOOK, DEPTH), (NOOK, CLOSET_END), (0, CLOSET_END)]
    sheet("Shell", "Floor", [(x, y, 0) for x, y in corners], planks())
    sheet("Shell", "Ceiling", [(x, y, HEIGHT) for x, y in reversed(corners)], material("Ceiling", "E6E4DE", .95))
    for a, b in zip(corners, corners[1:] + corners[:1]):
        if a[1] == b[1] == DEPTH:                   # the window wall has an opening
            xs, zs = [NOOK, *WINDOW, WIDTH], [0, room.SILL, room.HEAD, HEIGHT]
            mesh = bpy.data.meshes.new("Wall")      # one sheet, so the baked light has no joins
            mesh.from_pydata([(x, DEPTH, z) for z in zs for x in xs], [],
                             [(r * 4 + c, r * 4 + c + 1, r * 4 + c + 5, r * 4 + c + 4) for r in range(3) for c in range(3) if (r, c) != (1, 1)])
            room.add("Shell", "Wall", mesh, wall)
        else:
            sheet("Shell", "Wall", [(*b, 0), (*a, 0), (*a, HEIGHT), (*b, HEIGHT)], wall)
        way = (Vector(b) - Vector(a)).normalized()
        depth = Vector((-way.y, way.x)) * .012      # skirting stands off into the room
        xs, ys = zip(a, b, Vector(a) + depth, Vector(b) + depth)
        box("Shell", "Skirting", (min(xs), max(xs)), (min(ys), max(ys)), (0, .08), white, .004)

    blind = material("Blind_Slats", "F4F4F2", .5)
    shader = next(n for n in blind.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Emission Color"].default_value = room.linear("FFD59A")      # low sun through the slats
    shader.inputs["Emission Strength"].default_value = .28
    room.build_window(WINDOW, white, blind, tilt=31)     # in line with the sun, so it gets through

    glow = material("Window_Glow", "FFE0AE", 1, 1.6)   # daylight round the edge of the blind
    box("Window", "Glow", (WINDOW[0] + .014, WINDOW[1] - .014), (DEPTH + .05, DEPTH + .054), (room.HEAD - .022, room.HEAD - .013), glow)
    for x in (WINDOW[0] + .013, WINDOW[1] - .017):
        box("Window", "Glow", (x, x + .004), (DEPTH + .05, DEPTH + .054), (room.SILL + .03, room.HEAD - .02), glow)

    before = set(bpy.data.objects)                  # the entry door is not in the video
    room.build_opening("Door", (2.175, 2.975), 1, white, metal, knob=2.245)
    move(set(bpy.data.objects) - before, Matrix.Translation((0, HALL_END, 0)))
    for z in (.25, 1.05, 1.80):
        box("Shell", "Hinge", (2.968, 2.982), (HALL_END + .006, HALL_END + .022), (z, z + .09), metal, .002)
    box("Shell", "Wall_Plate", (.63, .71), (0, .008), (2.24, 2.37), white, .003)
    build_plates(white)


def build_plates(white):
    """Wall sockets."""
    dark = material("Socket_Slots", "3A3A3A", .8)
    into = {"left": Matrix.Rotation(math.pi / 2, 4, "Z"), "back": Matrix.Rotation(math.pi, 4, "Z")}
    for at, wall in (((WIDTH, .12, .38), "left"), ((1.42, DEPTH, .34), "back"), ((1.55, DEPTH, 1.06), "back")):
        parts = [box("Shell", "Plate", (-.036, .036), (0, .006), (-.058, .058), white, .002)]
        for z in (-.022, .022):
            parts += [box("Shell", "Slot", (x - .0015, x + .0015), (.006, .0068), (z - .005, z + .006), dark) for x in (-.007, .007)]
        move(parts, Matrix.Translation(at) @ into[wall])


def build_closet():
    """Two sliding mirrored doors under a white header."""
    white = material("Closet_Header", "ECEBE7", .5)
    frame = material("Mirror_Frame", "D4D6D8", .3)
    mirror = material("Mirror_Glass", "F2F5F4", 0)
    next(n for n in mirror.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Metallic"].default_value = 1
    y0, y1, top = .20, 2.03, 2.03
    box("Closet", "Header", (0, .075), (y0 - .03, y1 + .03), (top, top + .11), white, .003)
    box("Closet", "Header_Lip", (.075, .084), (y0 - .03, y1 + .03), (top + .098, top + .11), white, .002)
    box("Closet", "Track", (0, .07), (y0, y1), (0, .010), frame, .002)
    for x in (.002, .032, .062):                    # raised guides the doors run between
        box("Closet", "Guide", (x, x + .004), (y0, y1), (.010, .018), frame)
    for y in ((y0 - .03, y0), (y1, y1 + .03)):
        box("Closet", "Jamb", (0, .06), y, (0, top), white, .002)
    for x, (a, b) in ((.008, (y0, 1.14)), (.038, (1.09, y1))):
        for y in ((a, a + .022), (b - .022, b)):
            box("Closet", "Mirror_Frame", (x, x + .022), y, (.018, top), frame, .002)
            box("Closet", "Finger_Groove", (x + .022, x + .0226), (y[0] + .008, y[1] - .008), (.05, top - .03), material("Groove", "8E9194", .4))
        for z in ((.018, .048), (top - .025, top)):
            box("Closet", "Mirror_Frame", (x, x + .022), (a + .022, b - .022), z, frame, .002)
        sheet("Mirror", "Mirror", [(x + .012, y, z) for y, z in
              ((a + .02, .04), (b - .02, .04), (b - .02, top - .02), (a + .02, top - .02))], mirror)


def build_dresser():
    black = room.wood("Dresser_Black", "13100F", "2A2422")
    gap = material("Dresser_Gap", "050505", .9)
    g, x0, x1, back, front, top = "Dresser", .44, 1.46, .016, .47, DRESSER_TOP
    box(g, "Body", (x0 + .02, x1 - .02), (back, front - .02), (.03, top - .02), gap)
    box(g, "Top", (x0, x1), (back, front), (top - .022, top), black["x"], .002)
    for x in ((x0, x0 + .02), (x1 - .02, x1)):
        box(g, "Side", x, (back, front), (0, top - .022), black["z"], .0015)
    box(g, "Plinth", (x0 + .02, x1 - .02), (front - .05, front - .035), (0, .04), black["x"])
    height = (top - .022 - .04) / 3
    for i in range(3):
        z = .04 + i * height
        box(g, "Drawer", (x0 + .024, x1 - .024), (front - .02, front - .002), (z, z + height - .024), black["x"], .003, 3)
        box(g, "Drawer_Lip", (x0 + .024, x1 - .024), (front - .034, front - .022), (z + height - .024, z + height - .012), black["x"])
    room.build_nest_hub((.60, .14, top), 162)


def build_hamper():
    fabric = room.textured("Hamper_Fabric", "0F0F11", "1A1A1D", (260, 260, 260), .9, bump=.5, detail=2)
    trim, metal = material("Hamper_Trim", "26272A", .8), material("Hamper_Rim", "6C6E72", .35)
    x, y, top = (.05, .39), (.06, .42), .66
    middle = Vector((sum(x) / 2, sum(y) / 2))
    rim = [(x[0], y[0], top), (x[1], y[0], top), (x[1], y[1], top), (x[0], y[1], top)]
    at = lambda scale, z: [(*(middle + (Vector(p[:2]) - middle) * scale), z) for p in rim]
    foot = at(.86, .004)
    mesh = bpy.data.meshes.new("Hamper")
    mesh.from_pydata(foot + rim, [], [(3, 2, 1, 0)] + [(i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4) for i in range(4)])
    room.add("Hamper", "Hamper", mesh, fabric).modifiers.new("Thickness", "SOLIDIFY").thickness = .006
    loop("Hamper", "Rim", rim, .006, metal)
    loop("Hamper", "Binding", at(1.012, top - .035), .004, trim)
    loop("Hamper", "Binding", at(.878, .03), .004, trim)
    for a, b in zip(at(.872, .02), at(1.006, top - .01)):
        cord("Hamper", "Corner_Seam", [a, b], .0035, trim, smooth=False)
    for px in (x[0] - .004, x[1] + .004):           # carry handles on both sides
        cord("Hamper", "Handle", [(px, .19, top - .05), (px, .19, top - .13), (px, .21, top - .16), (px, .27, top - .16),
                                  (px, .29, top - .13), (px, .29, top - .05)], .006, trim)
    box("Hamper", "Label", (.20, .24), (.4115, .4135), (.52, .545), material("Hamper_Label", "B9BABC", .5))


def import_models(filename, positions, *, reset_roots=False):
    """Append only the requested collections, leaving the studio cameras and lights behind."""
    with bpy.data.libraries.load(str(Path(__file__).parent / filename)) as (_, assets):
        assets.collections = list(positions)
    for collection in assets.collections:
        bpy.context.scene.collection.children.link(collection)
        for obj in collection.all_objects:
            # Bag roots are offset for their side-by-side studio render.
            if reset_roots and obj.type == "EMPTY" and not obj.parent:
                obj.location.zero()
            if obj.type == "CURVE":
                obj.data.resolution_u = 1 if obj.name == "Jaw seam" else 3
                obj.data.bevel_resolution = 1
                continue
            # Reduce each small piece independently so the teeth, eyes and letters survive.
            if obj.type == "MESH" and obj["group"] in ("Gator", "Amazon", "North_Face", "Case_Logic"):
                limit = 64
                if obj.name == "Stuffed body":
                    limit = 570
                elif obj.name.startswith(("Tooth", "Nostril", "Catchlight", "Crown button")):
                    limit = 26
                elif obj.name.startswith(("Embroidery", "Logic", "Case")):
                    limit = 440
                elif obj.name in ("Muzzle", "Pale jaw", "Football jersey", "Gator head"):
                    limit = 140
                count = len(obj.data.loop_triangles)
                if count > limit:
                    obj.modifiers.new("Room detail", "DECIMATE").ratio = limit / count

    # Freeze the whole hierarchy in room coordinates, including the curved seams and smiles.
    graph = bpy.context.evaluated_depsgraph_get()
    for collection in assets.collections:
        transform = positions[collection.name]
        for obj in collection.all_objects:
            if obj.type not in ("MESH", "CURVE"):
                continue
            mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(graph), depsgraph=graph)
            mesh.transform(transform @ obj.matrix_world)
            part = bpy.data.objects.new(obj.name, mesh)
            part["group"] = obj["group"]
            bpy.context.scene.collection.objects.link(part)
        bpy.context.scene.collection.children.unlink(collection)


def build_posters():
    """Roger's own posters, from his video of the wall with their lettering reset. The artwork is by Michael Kreiser."""
    for name, y in (("because-the-internet", .81), ("through-the-wire", .31)):
        mat = pictured(f"Poster_{name}", Path(__file__).with_name("posters") / f"{name}.jpg", .6)
        x, half, low, high = WIDTH - .003, .203, .975, 1.585          # 16 x 24 inches
        poster = sheet("Posters", "Poster", [(x, y + half, low), (x, y - half, low), (x, y - half, high), (x, y + half, high)], mat)
        for corner, at in zip(poster.data.uv_layers.new(name="UVMap").data, ((0, 0), (1, 0), (1, 1), (0, 1))):
            corner.uv = at


def build_rack():
    rack = Matrix.Translation((2.738, 1.20, 0))
    import_models("shoes/Shoe-Rack.blend", {"Footwear": rack, "Shoe rack": rack})
    top = .47
    shell, vent = material("Purifier_White", "F2F2F0", .4), material("Purifier_Vent", "6E7174", .5)
    c = (2.87, 1.41)
    tube("Purifier", "Body", (*c, top + .006), (*c, top + .24), .068, shell, 48)
    tube("Purifier", "Base", (*c, top), (*c, top + .006), .062, vent, 48)
    for i in range(7):                              # intake slots round the lower half
        tube("Purifier", "Slot", (*c, top + .022 + i * .011), (*c, top + .026 + i * .011), .0684, vent, 48)
    tube("Purifier", "Rim", (*c, top + .24), (*c, top + .244), .064, shell, 48)
    tube("Purifier", "Grille", (*c, top + .244), (*c, top + .2445), .054, vent, 40)
    for i in range(1, 5):
        loop("Purifier", "Grille_Ring", [(c[0] + u, c[1] + v, top + .2455) for u, v in rounded(.022 * i, .022 * i, 2)], .0014, shell)
    tube("Purifier", "Button", (*c, top + .244), (*c, top + .2475), .010, material("Purifier_Light", "9CD6FF", .3, 1.2), 20)


def build_pillow(at, cloth, piping):
    """Plump in the middle with pinched corners, creases and a piped seam."""
    wide, deep, thick, columns, rows = .66, .44, .20, 34, 24
    outline = lambda u, v: (wide / 2 * u * (1 - .07 * (1 - v * v)), deep / 2 * v * (1 - .08 * (1 - u * u)))
    parts = []
    for side in (1, -1):
        verts, faces = [], []
        for r in range(rows + 1):
            for c in range(columns + 1):
                u, v = 2 * c / columns - 1, 2 * r / rows - 1
                full = ((1 - u ** 4) * (1 - v ** 4)) ** .5
                crease = noise.fractal(Vector((u * 3 + at[0], v * 2.4, side)), 1, 2, 3) * .016 * full ** .5
                verts.append((*outline(u, v), side * (thick / 2 * full ** .8 + crease)))
        for r in range(rows):
            for c in range(columns):
                a = r * (columns + 1) + c
                face = (a, a + 1, a + columns + 2, a + columns + 1)
                faces.append(face if side > 0 else face[::-1])
        mesh = bpy.data.meshes.new("Pillow")
        mesh.from_pydata(verts, [], faces)
        parts.append(room.add("Bed", "Pillow", mesh, cloth, smooth=True))
    edge = [(i / 8 - 1, -1) for i in range(16)] + [(1, i / 6 - 1) for i in range(12)]
    edge += [(-u, -v) for u, v in edge]
    parts.append(loop("Bed", "Pillow_Piping", [(*outline(u, v), 0) for u, v in edge], .0045, piping))
    move(parts, Matrix.Translation(at))


def build_bed():
    metal = material("Bed_Metal", "1C1C1E", .45)
    sheet_ = room.textured("Sheet_Grey", "959392", "A3A1A0", (5, 14, 5), .95, bump=.6, detail=4)
    cloth = room.textured("Pillow_Charcoal", "494749", "545254", (260, 260, 260), .95, bump=.25, detail=2)
    piping, cover = material("Pillow_Piping", "3A383A", .9), quilted("Comforter_Charcoal", "454345", "525052")
    x0, x1, y0, y1 = 1.66, WIDTH - .02, 1.66, DEPTH - .03
    rail, top = .36, .66
    for x in ((x0, x0 + .035), (x1 - .035, x1)):
        box("Bed", "Rail", x, (y0, y1), (rail - .05, rail), metal, .003)
        for y in ((y0, y0 + .04), ((y0 + y1) / 2 - .02, (y0 + y1) / 2 + .02), (y1 - .04, y1)):
            box("Bed", "Leg", (x[0], x[0] + .04), y, (.006, rail - .05), metal, .003)
            box("Bed", "Foot", (x[0] - .003, x[0] + .043), (y[0] - .003, y[1] + .003), (0, .012), piping, .002)
    for y in ((y0, y0 + .035), (y1 - .035, y1)):
        box("Bed", "Rail", (x0, x1), y, (rail - .05, rail), metal, .003)
    for i in range(12):
        y = y0 + .10 + i * (y1 - y0 - .2) / 11
        box("Bed", "Slat", (x0 + .035, x1 - .035), (y - .02, y + .02), (rail - .018, rail - .004), metal)
    mattress = (x0 + .01, x1 - .01), (y0 + .01, y1 - .01)
    box("Bed", "Mattress", *mattress, (rail, top), sheet_, .05, 5)
    end = y1 - .66
    room.duvet("Comforter", (mattress[0][0] - .035, mattress[0][1]), (y0 - .025, end), top + .015, .24, cover)
    under = material("Comforter_Underside", "6A676A", .95)      # turned back at the pillow end
    soft_box("Bed", "Turned_Edge", ((x0 + x1) / 2 - .012, end - .085, top + .058), (x1 - x0 + .03, .22, .05), under, 7, 56, .010)
    for x in (x0 + .35, x1 - .35):
        build_pillow((x, y1 - .26, top + .095), cloth, piping)


def build_desk():
    top_ = room.textured("Desk_Top", "17181B", "202125", (40, 4, 4), .5, bump=.08, detail=4)
    frame, dark = material("Desk_Frame", "3B3D41", .4), material("Desk_Dark", "111214", .6)
    g, x0, x1, y0, y1 = "Desk", .0, 1.58, DEPTH - .66, DEPTH - .05
    box(g, "Top", (x0, x1), (y0, y1), (DESK_TOP - .02, DESK_TOP), top_, .002)
    for y in ((y0 + .01, y0 + .04), (y1 - .04, y1 - .01)):
        box(g, "Rail", (x0 + .01, x1 - .01), y, (DESK_TOP - .055, DESK_TOP - .02), frame, .002)
        for x in (x0 + .01, x1 - .05):
            box(g, "Leg", (x, x + .04), y, (.012, DESK_TOP - .055), frame, .002)
            tube(g, "Leveller", (x + .02, sum(y) / 2, 0), (x + .02, sum(y) / 2, .014), .014, dark, 16)
            for z in (DESK_TOP - .035, DESK_TOP - .047):
                tube(g, "Bolt", (x + .02, y[0] - .003, z), (x + .02, y[0], z), .004, dark, 8)
    for x in (x0 + .015, x1 - .045):
        box(g, "Side_Rail", (x, x + .03), (y0 + .04, y1 - .04), (.10, .13), frame, .002)

    lid = room.build_laptop("A9ABAF", (.78, y0 + .16, DESK_TOP), -3)
    editor, side = material("Editor", "1B1E26", .3, .7), material("Editor_Side", "262A35", .3, .7)
    inks = [material(f"Editor_{c}", c, .3, .9) for c in ("7FB2E5", "C9CED8", "8CC58A", "D99A5B")]
    parts = [box("Laptop", "Editor", (-.1645, .1645), (-.0016, -.0011), (.0285, .2150), editor),
             box("Laptop", "Editor_Side", (-.1645, -.110), (-.0019, -.0016), (.0285, .2150), side)]
    for i in range(9):
        z = .200 - i * .012
        parts.append(box("Laptop", "File", (-.156, -.156 + .020 + .017 * ((i * 7) % 3) / 2), (-.0022, -.0019), (z, z + .0035), inks[1]))
    for i in range(14):                             # blocks of colour standing in for code
        u, z = -.098 + .012 * ((i * 5) % 4), .200 - i * .0118
        for k in range(1 + (i * 3) % 3):
            width = .022 + .014 * ((i + 2 * k) % 4)
            parts.append(box("Laptop", "Code", (u, u + width), (-.0019, -.0016), (z, z + .0042), inks[(i + k) % 4]))
            u += width + .007
    move(parts, lid)

    shell, screen = material("Tablet_Shell", "2A2B2E", .4), material("Tablet_Screen", "1E2733", .3, .7)
    tablet = [box("Tablet", "Body", (-.125, .125), (0, .007), (0, .18), shell, .003),
              box("Tablet", "Display", (-.117, .117), (-.0006, 0), (.008, .172), screen),
              box("Tablet", "Folio", (-.125, .125), (.008, .012), (0, .18), dark, .002),
              box("Tablet", "Panel", (.030, .108), (-.0010, -.0006), (.100, .160), inks[2])]
    tablet += [box("Tablet", "Row", (-.108, -.108 + .06 + .02 * (i % 3)), (-.0010, -.0006), (.150 - i * .015, .155 - i * .015), inks[1]) for i in range(8)]
    move(tablet, Matrix.Translation((1.28, y0 + .30, DESK_TOP + .004)) @ Matrix.Rotation(math.radians(-12), 4, "Z") @ Matrix.Rotation(math.radians(-22), 4, "X"))
    box("Tablet", "Folio_Stand", (1.17, 1.40), (y0 + .30, y0 + .42), (DESK_TOP, DESK_TOP + .004), dark, .001)
    soft_box("Mouse", "Mouse", (1.17, y0 + .15, DESK_TOP + .016), (.062, .105, .034), shell, 3, 28)
    tube("Mouse", "Wheel", (1.166, y0 + .182, DESK_TOP + .029), (1.174, y0 + .182, DESK_TOP + .029), .006, inks[1], 16)


def build_chair():
    """Black mesh office chair with a looped headrest, turned a little from the desk."""
    frame, pad = material("Chair_Frame", "1B1C1E", .45), room.textured("Chair_Seat", "121214", "1D1D20", (240, 240, 240), .95, bump=.5, detail=2)
    mesh_, metal = room.textured("Chair_Mesh", "1C1D20", "303237", (18, 18, 420), .9, bump=.6, detail=1), material("Chair_Metal", "85888C", .3)
    g = "Chair"
    waist = lambda x, z: x * (.72 + .28 * (z + .265) / .53)     # the back narrows toward the seat
    bow = lambda x: .55 * x * x                                 # and wraps round the sitter
    outline = [(waist(x, z), z) for x, z in rounded(.50, .53, 3.4)]
    back = [loop(g, "Back_Frame", [(x, bow(x), z + .785) for x, z in outline], .017, frame),
            loop(g, "Headrest", [(x, .02 + bow(x), z + 1.165) for x, z in rounded(.34, .17, 3)], .024, frame)]
    verts, faces, columns, rows = [], [], 14, 18
    for r in range(rows + 1):
        z = -.262 + .524 * r / rows
        half = waist(.25 * (1 - abs(z / .265) ** 3.4) ** (1 / 3.4), z)
        verts += [(x, bow(x) + .004, z + .785) for x in (half * (2 * c / columns - 1) for c in range(columns + 1))]
    for r in range(rows):
        for c in range(columns):
            a = r * (columns + 1) + c
            faces.append((a, a + 1, a + columns + 2, a + columns + 1))
    web = bpy.data.meshes.new("Back_Mesh")
    web.from_pydata(verts, [], faces)
    back.append(room.add(g, "Back_Mesh", web, mesh_, smooth=True))
    back += [cord(g, "Spine", [(0, -.02, .42), (0, -.075, .55), (0, -.065, .75), (0, -.045, .95), (0, -.02, 1.09)], .020, frame),
             soft_box(g, "Lumbar", (0, .012, .665), (.27, .030, .085), pad, 5, 28)]
    back += [cord(g, "Rib", [(0, -.066, z), (side * .11, -.035, z + .02), (side * waist(.235, z - .785), .02, z + .03)], .010, frame)
             for z in (.63, .88) for side in (-1, 1)]
    back.append(tube(g, "Headrest_Clamp", (0, -.012, 1.04), (0, .006, 1.09), .024, frame, 16))
    move(back, Matrix.Translation((0, -.25, 0)) @ Matrix.Rotation(math.radians(6), 4, "X"))
    parts = back + [soft_box(g, "Seat", (0, .02, .485), (.50, .50, .085), pad, 5, 52, .004),
                    soft_box(g, "Seat_Shell", (0, .02, .455), (.47, .47, .050), frame, 5, 36)]
    for side in (-1, 1):
        x = side * .29
        parts += [soft_box(g, "Arm_Pad", (x, .02, .685), (.088, .26, .036), pad, 5, 28),
                  box(g, "Arm_Plate", (x - .03, x + .03), (-.06, .08), (.655, .668), frame, .003),
                  tube(g, "Arm_Sleeve", (x, 0, .45), (x, 0, .585), .024, frame, 20), tube(g, "Arm_Post", (x, 0, .58), (x, 0, .66), .017, metal, 20),
                  tube(g, "Arm_Button", (x + side * .022, 0, .565), (x + side * .029, 0, .565), .008, metal, 12),
                  cord(g, "Arm_Bracket", [(x, 0, .46), (x, 0, .425), (side * .14, 0, .425)], .017, frame)]
    parts += [cord(g, "Lever", [(.08, .06, .405), (.20, .08, .40), (.255, .09, .405)], .006, frame), soft_box(g, "Lever_Tip", (.27, .092, .406), (.05, .022, .012), frame, 4, 16),
              tube(g, "Tension_Knob", (0, .13, .395), (0, .19, .395), .022, frame, 20), tube(g, "Gas_Lift", (0, 0, .20), (0, 0, .385), .0275, metal, 24)]
    parts += room.chair_base(g, frame)
    move(parts, Matrix.Translation((.42, 2.52, 0)) @ Matrix.Rotation(math.radians(-24), 4, "Z"))


def build_fridge():
    black = room.textured("Fridge_Black", "1A1B1E", "202125", (190, 190, 190), .38, bump=.12, detail=2)
    seam = material("Fridge_Seam", "060606", .8)
    g, y, top = "Fridge", (CLOSET_END + .04, CLOSET_END + .52), .84
    box(g, "Body", (NOOK + .04, -.13), y, (.02, top), black, .006)
    box(g, "Seam", (-.13, -.122), (y[0] + .01, y[1] - .01), (.05, top - .01), seam)
    box(g, "Door", (-.122, -.075), y, (.05, top - .045), black, .010, 3)
    box(g, "Handle", (-.122, -.088), y, (top - .035, top - .002), black, .006)
    box(g, "Handle_Recess", (-.120, -.080), (y[0] + .012, y[1] - .012), (top - .046, top - .034), seam)
    box(g, "Badge", (-.0752, -.0744), (y[0] + .20, y[0] + .28), (top - .088, top - .074), material("Fridge_Badge", "9EA1A5", .3), .0003)
    for i in range(5):
        box(g, "Kick_Vent", (-.1295, -.1285), (y[0] + .05, y[1] - .05), (.024 + i * .005, .026 + i * .005), seam)
    for x in (NOOK + .07, -.16):
        for at in (y[0] + .04, y[1] - .04):
            tube(g, "Foot", (x, at, 0), (x, at, .022), .016, seam, 16)


def build_lamp():
    metal = material("Lamp_Metal", "1A1A1C", .45)
    shade = room.textured("Lamp_Shade", "DDD0B8", "EBE1CD", (260, 260, 6), .9, detail=2)     # woven linen
    x, y, foot, top, half = NOOK + .22, DEPTH - .22, 1.30, 1.58, .13
    for a in (-half, half):
        for b in (-half, half):
            box("Lamp", "Post", (x + a - .007, x + a + .007), (y + b - .007, y + b + .007), (0, foot), metal, .001)
    for z in (.10, .45, .78, 1.04):
        box("Lamp", "Shelf", (x - half, x + half), (y - half, y + half), (z, z + .010), metal, .001)
        for a in (-half, half):
            box("Lamp", "Shelf_Rail", (x + a - .005, x + a + .005), (y - half, y + half), (z - .012, z), metal)
            box("Lamp", "Shelf_Rail", (x - half, x + half), (y + a - .005, y + a + .005), (z - .012, z), metal)
    ring = [(x - half, y - half), (x + half, y - half), (x + half, y + half), (x - half, y + half)]
    for a, b in zip(ring, ring[1:] + ring[:1]):
        sheet("Shade", "Shade", [(*a, foot), (*b, foot), (*b, top), (*a, top)], shade)
    for z in (foot, top):
        loop("Lamp", "Shade_Rim", [(*p, z) for p in ring], .003, material("Shade_Rim", "C9A46C", .8))
    cord("Lamp", "Pull_Chain", [(x + .05, y - .05, foot + .04), (x + .05, y - .05, foot - .10)], .0014, material("Chain", "B08A4A", .3), smooth=False)


def build_fan():
    dark, iron = room.wood("Fan_Bronze", "241E1B", "352C27")["x"], material("Fan_Iron", "1C1917", .35)
    x, y = 1.50, 1.75
    tube("Fan", "Rod", (x, y, HEIGHT - .16), (x, y, HEIGHT), .014, iron)
    for z, radius, height in ((HEIGHT - .045, .065, .045), (HEIGHT - .165, .085, .02), (HEIGHT - .245, .112, .08), (HEIGHT - .275, .088, .03), (HEIGHT - .295, .045, .02)):
        tube("Fan", "Motor", (x, y, z), (x, y, z + height), radius, iron, 40)
    for i in range(5):
        parts = [box("Fan", "Blade", (.17, .63), (-.062, .062), (-.004, .004), dark, .003), soft_box("Fan", "Blade_Tip", (.625, 0, 0), (.05, .122, .008), dark, 4, 20),
                 box("Fan", "Iron", (.09, .23), (-.018, .018), (.004, .010), iron, .002), box("Fan", "Iron_Plate", (.18, .25), (-.040, .040), (.004, .008), iron, .002)]
        parts += [tube("Fan", "Screw", (.215, side * .025, -.0065), (.215, side * .025, -.004), .006, iron, 10) for side in (-1, 0, 1)]
        move(parts, Matrix.Translation((x, y, HEIGHT - .23)) @ Matrix.Rotation(2 * math.pi * i / 5 + .35, 4, "Z") @ Matrix.Rotation(math.radians(11), 4, "X"))
    for side in (-1, 1):
        cord("Fan", "Pull_Chain", [(x + side * .03, y, HEIGHT - .29), (x + side * .03, y, HEIGHT - .46)], .0013, iron, smooth=False)
        soft_box("Fan", "Chain_End", (x + side * .03, y, HEIGHT - .47), (.012, .012, .028), iron, 2.5, 12)


def light_room():
    """Evening: the last sun across the bed, warm sky behind the blinds and cooler light in the entry."""
    world = bpy.data.worlds.new("Room_World")
    bpy.context.scene.world = world
    world.use_nodes = True
    next(n for n in world.node_tree.nodes if n.type == "BACKGROUND").inputs[1].default_value = 0
    middle, high = sum(WINDOW) / 2, (room.SILL + room.HEAD) / 2
    room.area("Window_Light", (middle, DEPTH - .06, high), (middle, 0, high - .3), (1.15, 1.35), 9, "FFDDB0")
    room.area("Entry", (2.445, -.75, HEIGHT - .03), (2.445, -.75, 0), (.7, .7), 14, "E6FFF4")
    room.area("Ceiling_Fill", (1.4, 1.7, HEIGHT - .3), (1.4, 1.7, 0), (1.8, 1.8), 37, "FFF1DE")
    room.area("Ceiling_Bounce", (1.4, 1.7, 1.9), (1.4, 1.7, HEIGHT), (2.2, 2.2), 7, "FFF1DE")
    room.sunlight((.8, -1, -.6), 11)
    for obj in bpy.context.scene.objects:
        if obj.type == "LIGHT":                     # keeps light panels out of the mirror
            obj.visible_glossy = False


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_shell()
    build_closet()
    build_dresser()
    build_hamper()
    import_models("backpacks/Backpacks-Web.blend", {
        "North Face Connector": Matrix.Translation((1.63, 0, 1.22)),
        "Case Logic": Matrix.Translation((WIDTH, 1.26, 1.18)) @ Matrix.Rotation(math.pi / 2, 4, "Z"),
    }, reset_roots=True)
    build_posters()
    build_rack()
    build_bed()
    build_desk()
    build_chair()
    build_fridge()
    build_lamp()
    build_fan()
    light_room()


# How build-room.py should export this room; room.js stands the visitor in the same place.
room.STAND = (1.45, 1.75, 1.5)
room.ROOM = ("Shell", "Window", "Closet")
room.TRIANGLES = {"Bed": 9000, "Chair": 6500, "Backpack_Grey": 3450, "Backpack_Dark": 2650,
                  "Laptop": 2600, "Fan": 2200, "Purifier": 1400, "Keychain": 180,
                  "Keys": 356, "Wallet": 170, "AirPods": 220,
                  "North_Face": 1020, "Case_Logic": 750,
                  "Shoes": 4000, "Silver_Runners": 4200, "Work_Boots": 4100, "Clogs": 2450}
room.DETAIL = {"Floor_Planks": 1.5, "Wall_Warm_White": .5, "Ceiling": .35, "White_Paint": .7, "Hub_Screen": 6,
               "Poster_because-the-internet": 5, "Poster_through-the-wire": 5,
               "Slate nylon": 2, "Charcoal twill": 2, "Ivory thread": 6, "Black felt": 6, "Antique pewter": 6,
               "Pumpkin velour": 4, "Clover fleece": 4, "Leaf fleece": 4, "Pistachio fleece": 4, "Royal blue": 5, "Jersey": 4,
               "Black calfskin": 5, "Wallet lining": 3, "Edge ink": 3, "AirPods shell": 6,
               "Brushed nickel": 5, "Polished steel": 5, "Status LED": 8,
               "Oxblood": 3, "Heel tab": 4, "Foam": 3, "Silver foil": 3, "Pewter": 3, "Nubuck": 2,
               "Cloud mesh": 2, "Pearl mesh": 2, "Honey leather": 2, "Padded collar": 2,
               "Clog_Cork": 3, "Clog_Suede": 2, "Clog_Footbed": 2}
visitor_eyes = room.visitor_eyes


def eyes_and_mirror():
    """Whatever the mirror's surface can see also shows in the reflection."""
    yield from visitor_eyes()
    for y in (.3, .7, 1.1, 1.5, 1.9):
        for z in (.15, .7, 1.25, 1.9):
            yield Vector((.075, y, z))


room.visitor_eyes = eyes_and_mirror

if __name__ == "__main__":
    build()
    if "--" in sys.argv:
        room.render_views(sys.argv[sys.argv.index("--") + 1])
    else:
        room.export(room.ROOT / "site/assets/room/current.glb")
