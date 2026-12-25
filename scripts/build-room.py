"""Model Roger's childhood bedroom from his description, bake its light and export it for the site.

Run from the repository root to write site/assets/room/bedroom.glb:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python scripts/build-room.py
Add "-- OUTPUT_DIR" to render preview pictures there instead.

Metres. x runs left to right and y from the door wall to the window wall, seen from the door.
"""
import bmesh
import bpy
import math
import random
import sys
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WIDTH, DEPTH, HEIGHT = 3.4, 3.4, 2.5
WALL = 0.16
WINDOWS = ((0.35, 1.25), (1.95, 2.85))   # x ranges, either side of the desk
SILL, HEAD = 0.88, 2.12
DESK_X, DESK_TOP = (1.065, 2.135), 0.76
HALL, HALL_DEPTH, HALL_TOP = 1.0, 0.70, 2.12  # the short way in beside the closet, under a lower ceiling
CHAIR = (1.24, 2.42)
BOOKSHELF_TOP = 0.80                         # just above the desk
random.seed(4)


# ------------------------------------------------------------------ materials
def linear(hex_colour):
    channels = [int(hex_colour[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in channels) + (1.0,)


def material(name, colour, roughness=.7, emission=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Base Color"].default_value = linear(colour)
    shader.inputs["Roughness"].default_value = roughness
    if emission:
        shader.inputs["Emission Color"].default_value = linear(colour)
        shader.inputs["Emission Strength"].default_value = emission
    return mat


def textured(name, dark, light, scale, roughness=.6, bump=0.0, detail=6):
    """Noise between two colours in object space; scale stretches it into wood grain."""
    mat = material(name, dark, roughness)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    coords, mapping = nodes.new("ShaderNodeTexCoord"), nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = scale
    pattern, ramp = nodes.new("ShaderNodeTexNoise"), nodes.new("ShaderNodeValToRGB")
    pattern.inputs["Scale"].default_value = 1
    pattern.inputs["Detail"].default_value = detail
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = .32, .68
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = linear(dark), linear(light)
    links.new(coords.outputs["Object"], mapping.inputs["Vector"])
    links.new(mapping.outputs["Vector"], pattern.inputs["Vector"])
    factor = next(o for o in pattern.outputs if o.type == "VALUE")
    links.new(factor, ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], shader.inputs["Base Color"])
    if bump:
        relief = nodes.new("ShaderNodeBump")
        relief.inputs["Strength"].default_value = bump
        relief.inputs["Distance"].default_value = .004
        links.new(factor, relief.inputs["Height"])
        links.new(relief.outputs["Normal"], shader.inputs["Normal"])
    return mat


def wood(name, dark, light):
    """One material per grain direction, keyed by the axis the grain follows."""
    return {axis: textured(f"{name}_{axis}", dark, light,
                           tuple(3 if a == axis else 60 for a in "xyz"), .5) for axis in "xyz"}


# ------------------------------------------------------------------ geometry
def pictured(name, path, roughness):
    """A material showing a picture through the mesh's own UVMap."""
    mat = material(name, "FFFFFF", roughness)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    uv, picture = nodes.new("ShaderNodeUVMap"), nodes.new("ShaderNodeTexImage")
    uv.uv_map = "UVMap"
    picture.image = bpy.data.images.load(str(path))
    links.new(uv.outputs["UV"], picture.inputs["Vector"])
    links.new(picture.outputs["Color"], next(n for n in nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"])
    return mat


def add(group, name, mesh, mat, smooth=False):
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj["group"] = group
    mesh.materials.append(mat)
    if smooth:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    return obj


def box(group, name, x, y, z, mat, bevel=0.0, segments=2):
    corners = [(a, b, c) for a in x for b in y for c in z]
    faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(corners, [], faces)
    obj = add(group, name, mesh, mat)
    if bevel:
        mod = obj.modifiers.new("Bevel", "BEVEL")
        mod.width, mod.segments = bevel, segments
        mesh.polygons.foreach_set("use_smooth", [True] * 6)
        obj.modifiers.new("Normals", "WEIGHTED_NORMAL").keep_sharp = True
    return obj


def tube(group, name, start, end, radius, mat, sides=12):
    start, end = Vector(start), Vector(end)
    turn = (end - start).to_track_quat("Z", "Y").to_matrix().to_4x4()
    verts, faces = [], []
    for base in (start, end):
        for i in range(sides):
            a = 2 * math.pi * i / sides
            verts.append(base + turn @ Vector((math.cos(a) * radius, math.sin(a) * radius, 0)))
    faces = [(i, (i + 1) % sides, (i + 1) % sides + sides, i + sides) for i in range(sides)]
    faces += [tuple(reversed(range(sides))), tuple(range(sides, 2 * sides))]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    obj = add(group, name, mesh, mat)
    mesh.polygons.foreach_set("use_smooth", [len(f) == 4 for f in faces])
    return obj


def lettering(group, name, text, height, matrix, mat):
    curve = bpy.data.curves.new(name, "FONT")
    curve.body, curve.size, curve.align_x, curve.resolution_u = text, height, "CENTER", 2
    source = bpy.data.objects.new(name, curve)
    mesh = bpy.data.meshes.new_from_object(source)
    bpy.data.objects.remove(source)
    mesh.materials.clear()
    mesh.transform(matrix)
    return add(group, name, mesh, mat)


def soft_box(group, name, centre, size, mat, power=5.0, steps=40, wrinkle=0.0, floor=None):
    """A rounded cushion shape (superellipsoid) with optional soft creases."""
    verts, faces = [], []
    rings = steps // 2
    curve = lambda v: math.copysign(abs(v) ** (2 / power), v)
    for i in range(rings + 1):
        lat = -math.pi / 2 + math.pi * i / rings
        for j in range(steps):
            lon = 2 * math.pi * j / steps
            flat = abs(math.cos(lat)) ** .45      # keeps the plan outline square
            p = Vector((curve(math.cos(lon)) * flat, curve(math.sin(lon)) * flat, math.sin(lat)))
            p = Vector((p.x * size[0] / 2, p.y * size[1] / 2, p.z * size[2] / 2))
            crease = noise.fractal(Vector((p.x * 5 + centre[0], p.y * 5, p.z * 2)), 1, 2, 3) * wrinkle
            verts.append(Vector(centre) + p + Vector((0, 0, crease)))
    for i in range(rings):
        for j in range(steps):
            k = (j + 1) % steps
            faces.append((i * steps + j, i * steps + k, (i + 1) * steps + k, (i + 1) * steps + j))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    return add(group, name, mesh, mat, smooth=True)


def duvet(name, x, y, top, drop, mat):
    """A cloth sheet over the mattress that folds down its open side and foot."""
    columns, rows, radius = 70, 100, .05
    verts, faces = [], []
    span_x, span_y = x[1] - x[0] + drop, y[1] - y[0] + drop

    def fold(distance):
        """Horizontal travel and fall for a point `distance` past the mattress edge."""
        if distance <= 0:
            return distance, 0
        angle = min(distance / radius, math.pi / 2)
        return radius * math.sin(angle), radius * (1 - math.cos(angle)) + max(0, distance - radius * math.pi / 2)

    for r in range(rows + 1):
        for c in range(columns + 1):
            # c = 0 is the wall side, r = 0 the pillow side.
            across, along = span_x * c / columns, span_y * r / rows
            over_x, over_y = across - (x[1] - x[0] - radius), along - (y[1] - y[0] - radius)
            past_x, past_y = max(0, over_x), max(0, over_y)
            past = math.hypot(past_x, past_y)       # drapes round the corner as one cone
            out, fall = fold(min(past, drop + radius))
            side, foot = (past_x / past, past_y / past) if past else (0, 0)
            px = x[0] + radius - min(0, over_x) - side * out
            py = y[0] + radius - min(0, over_y) - foot * out
            n = noise.fractal(Vector((across * 3.2, along * 2.4, 2)), 1, 2, 3)
            puff = .012 * n + .012 * noise.noise(Vector((across * 9, along * 4, 7)))
            wave = .009 * math.sin((along * side + across * foot) * 17 + n * 3) * min(1, fall / .12)
            verts.append((px - wave * side, py - wave * foot, top + .03 + puff * (1 if fall < .02 else .3) - fall))
    for r in range(rows):
        for c in range(columns):
            a = r * (columns + 1) + c
            faces.append((a, a + 1, a + columns + 2, a + columns + 1))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    obj = add("Bed", name, mesh, mat, smooth=True)
    solid = obj.modifiers.new("Thickness", "SOLIDIFY")
    solid.thickness = .012
    return obj


# ------------------------------------------------------------------ the room
def wall_grid(name, place, us, vs, mat, gaps=()):
    """One sheet of cells with some left out, so the baked light has no joins. It faces u x v."""
    n = len(us)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([place(u, v) for v in vs for u in us], [],
                     [(r * n + c, r * n + c + 1, r * n + n + c + 1, r * n + n + c)
                      for r in range(len(vs) - 1) for c in range(n - 1) if (r, c) not in gaps])
    add("Shell", name, mesh, mat)


def build_shell():
    wall = material("Wall_Light_Grey", "C9CBCD", .9)
    white = material("White_Paint", "F1F1EF", .5)
    ceiling = material("Ceiling", "EEEEEC", .95)
    carpet = textured("Carpet", "6E625B", "93867E", (160, 160, 160), 1, bump=.8, detail=3)
    blind = material("Blind_Slats", "F4F4F2", .5)
    metal = material("Handles", "B9BABC", .3)

    # Everything stops at the room's corners: any part outside would bake sunlight into the corner's edge.
    box("Shell", "Ceiling", (0, WIDTH), (0, DEPTH), (HEIGHT, HEIGHT + .05), ceiling)
    box("Shell", "Wall_Right", (WIDTH, WIDTH + WALL), (0, DEPTH), (0, HEIGHT), wall)
    end, xs, zs = -HALL_DEPTH, [0, HALL, WIDTH], [0, HALL_TOP, HEIGHT]
    wall_grid("Floor", lambda x, y: (x, y, 0), xs, [end, 0, DEPTH], carpet, [(0, 1)])
    wall_grid("Wall_Left", lambda y, z: (0, y, z), [end, 0, DEPTH], zs, wall, [(1, 0)])
    wall_grid("Wall_Door", lambda z, x: (x, 0, z), zs, xs, wall, [(0, 0)])
    wall_grid("Hall_Side", lambda z, y: (HALL, y, z), [0, HALL_TOP], [end, 0], wall)
    wall_grid("Hall_End", lambda z, x: (x, end, z), [0, HALL_TOP], [0, HALL], wall)
    wall_grid("Hall_Ceiling", lambda y, x: (x, y, HALL_TOP), [end, 0], [0, HALL], ceiling)
    wall_grid("Wall_Window", lambda x, z: (x, DEPTH, z), [0, *(e for w in WINDOWS for e in w), WIDTH],
              [0, SILL, HEAD, HEIGHT], wall, [(1, 1), (1, 3)])
    for x in WINDOWS:
        build_window(x, white, blind)

    for name, x, y in (("Left", (0, .014), (end, DEPTH)), ("Hall", (HALL - .014, HALL), (end, .014)),
                       ("Door", (HALL, 1.215), (0, .014)), ("Closet", (3.145, WIDTH), (0, .014)), ("Right", (WIDTH - .014, WIDTH), (0, DEPTH)),
                       ("Window", (0, WIDTH), (DEPTH - .014, DEPTH))):
        box("Shell", f"Skirting_{name}", x, y, (0, .09), white, .004)

    # The room door is at the end of the hall and swings in against the dresser's wall, onto the stopper.
    build_opening("Door", (.09, .89), 1, white, metal, end, lever=True)
    build_opening("Closet", (1.28, 3.08), 4, white, metal)
    at, rubber = (end + .74, .05), material("Door_Stopper_Rubber", "E9E8E4", .6)
    tube("Shell", "Door_Stopper_Base", (.014, *at), (.019, *at), .015, metal)
    tube("Shell", "Door_Stopper_Core", (.019, *at), (.082, *at), .0055, metal)
    for i in range(9):                              # the turns of its spring
        tube("Shell", "Door_Stopper_Spring", (.020 + i * .007, *at), (.024 + i * .007, *at), .009, metal)
    tube("Shell", "Door_Stopper_Tip", (.082, *at), (.098, *at), .012, rubber)


def build_window(x, white, blind, tilt=28):
    y0, y1 = DEPTH, DEPTH + WALL
    t = .012                                       # white lining of the recess
    box("Window", "Recess", (x[0], x[0] + t), (y0 - .002, y1), (SILL, HEAD), white)
    box("Window", "Recess", (x[1] - t, x[1]), (y0 - .002, y1), (SILL, HEAD), white)
    box("Window", "Recess", (x[0] + t, x[1] - t), (y0 - .002, y1), (HEAD - t, HEAD), white)
    box("Window", "Sill", (x[0] - .02, x[1] + .02), (y0 - .035, y1), (SILL - .012, SILL + .012), white, .004)
    f, glass = .035, (y1 - .05, y1 - .015)
    for z in ((SILL, SILL + f), (HEAD - f, HEAD), ((SILL + HEAD - f) / 2, (SILL + HEAD + f) / 2)):
        box("Window", "Frame", (x[0] + f, x[1] - f), glass, z, white, .003)     # between the sides: overlaps bake black
    for side in ((x[0], x[0] + f), (x[1] - f, x[1])):
        box("Window", "Frame", side, glass, (SILL, HEAD), white, .003)
    sky = material("Daylight", "FFEBCB", 1, 1.15)
    box("Sky", "Sky", (x[0] - .3, x[1] + .3), (y1 + .25, y1 + .26), (SILL - .5, HEAD + .5), sky)

    inner = (x[0] + t + .004, x[1] - t - .004)
    box("Window", "Blind_Rail", inner, (y0 + .03, y0 + .065), (HEAD - t - .035, HEAD - t), blind, .003)
    box("Window", "Blind_Base", inner, (y0 + .035, y0 + .06), (SILL + .016, SILL + .028), blind, .003)
    z, half = SILL + .045, .0125
    while z < HEAD - t - .045:
        slat = box("Window", "Blind_Slat", inner, (-half, half), (-.0006, .0006), blind)
        slat.data.transform(Matrix.Translation((0, y0 + .0475, z)) @ Matrix.Rotation(math.radians(tilt), 4, "X"))
        z += .022
    for cord in (inner[0] + .07, inner[1] - .07):
        box("Window", "Blind_Cord", (cord - .0008, cord + .0008), (y0 + .0467, y0 + .0483),
            (SILL + .02, HEAD - .04), blind)
    wand = inner[0] + .035
    box("Window", "Blind_Wand", (wand - .003, wand + .003), (y0 + .018, y0 + .024), (HEAD - .65, HEAD - .04), blind)


def build_opening(name, x, leaves, white, metal, y=0, lever=False, knob=None):
    top, trim = 2.03, .065
    box("Shell", f"{name}_Trim", (x[0] - trim, x[0]), (y, y + .018), (0, top + trim), white, .003)
    box("Shell", f"{name}_Trim", (x[1], x[1] + trim), (y, y + .018), (0, top + trim), white, .003)
    box("Shell", f"{name}_Trim", x, (y, y + .018), (top, top + trim), white, .003)
    width = (x[1] - x[0]) / leaves
    for i in range(leaves):
        a, b = x[0] + i * width + .002, x[0] + (i + 1) * width - .002
        box("Shell", f"{name}_Leaf", (a, b), (y, y + .008), (.01, top - .003), white, .002)
        inset = min(.09, width * .2)
        for z in ((.2, .92), (1.06, 1.88)):
            box("Shell", f"{name}_Panel", (a + inset, b - inset), (y + .008, y + .014), z, white, .005)
    if lever:                                       # pointing back across the door
        at = x[1] - .065
        tube("Shell", f"{name}_Lever", (at, y + .008, 1.0), (at, y + .018, 1.0), .027, metal, 24)
        tube("Shell", f"{name}_Lever", (at, y + .018, 1.0), (at, y + .060, 1.0), .010, metal, 16)
        box("Shell", f"{name}_Lever", (at - .115, at + .010), (y + .050, y + .064), (.990, 1.010), metal, .005, 3)
        return
    for at in (x[0] + width + .05, x[0] + width * 3 - .05) if leaves == 4 else (knob or x[1] - .07,):
        soft_box("Shell", f"{name}_Knob", (at, y + .045, 1.0), (.05, .05, .05), metal, 2, 20)


def build_desk():
    oak = wood("Desk_Brown", "4A2C1B", "704730")
    x0, x1 = DESK_X
    back, front, t = DEPTH - .016, DEPTH - .016 - .508, .018
    split = x1 - .37                                # left edge of the storage column
    g = "Desk"
    box(g, "Top", (x0, x1), (front, back), (DESK_TOP - .022, DESK_TOP), oak["x"], .002)
    side_y = (front + .03, back - .01)
    for name, x in (("Side_Left", x0 + .02), ("Side_Middle", split), ("Side_Right", x1 - .02 - t)):
        box(g, name, (x, x + t), side_y, (0, DESK_TOP - .022), oak["z"], .0015)
    box(g, "Back_Panel", (x0 + .02 + t, split), (back - .04, back - .025), (.36, DESK_TOP - .022), oak["x"])
    column = (split + t, x1 - .02 - t)
    box(g, "Column_Back", column, (back - .025, back - .013), (.07, DESK_TOP - .022), oak["z"])
    box(g, "Shelf_Bottom", column, side_y, (.07, .07 + t), oak["x"], .0015)
    box(g, "Shelf_Middle", column, side_y, (.40, .40 + t), oak["x"], .0015)
    box(g, "Plinth", column, (front + .045, front + .06), (0, .07), oak["x"])


def build_laptop(colour="25272B", at=(1.55, DEPTH - .016 - .508 + .03, DESK_TOP), turn=4):
    body = material("Laptop_Body", colour, .45)
    keys = material("Laptop_Keys", "0E0F11", .6)
    pad = material("Laptop_Trackpad", "34373C", .35)
    screen = material("Laptop_Screen", "1F5C9C", .3, .9)
    bar = material("Laptop_Taskbar", "16283D", .3, .7)
    icon = material("Laptop_Icons", "DDE8F4", .3, .8)
    g, w, d, h = "Laptop", .345, .235, .017
    parts = [box(g, "Base", (-w / 2, w / 2), (0, d), (.002, h), body, .004),
             box(g, "Trackpad", (-.052, .052), (.012, .078), (h, h + .0004), pad)]
    pitch, rows = .0192, 5
    for r in range(rows):
        for c in range(15):
            x = (c - 7) * .0205
            y = .092 + r * pitch
            if r == 0 and 4 <= c <= 9:
                if c == 4:
                    parts.append(box(g, "Space", (x - .0085, x + .0205 * 5 + .0085), (y, y + .0165), (h, h + .0015), keys, .001, 1))
                continue
            parts.append(box(g, "Key", (x - .0085, x + .0085), (y, y + .0165), (h, h + .0015), keys, .001, 1))
    lid = [box(g, "Lid", (-w / 2, w / 2), (0, .006), (0, .225), body, .003),
           box(g, "Display", (-w / 2 + .008, w / 2 - .008), (-.0006, 0), (.018, .215), screen),
           box(g, "Taskbar", (-w / 2 + .008, w / 2 - .008), (-.001, -.0006), (.018, .028), bar)]
    for i in range(5):
        x = (i - 2) * .011
        lid.append(box(g, "Icon", (x - .003, x + .003), (-.0014, -.001), (.020, .026), icon))
    hinge = Matrix.Translation((0, d - .006, h)) @ Matrix.Rotation(math.radians(-18), 4, "X")
    for obj in lid:
        obj.data.transform(hinge)
    place = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    for obj in parts + lid:
        obj.data.transform(place)
    return place @ hinge                             # where the lid is, for adding to its screen


def build_bookshelf():
    walnut = wood("Bookshelf_Walnut", "2C1D17", "513628")
    g, x0, x1, t, top = "Bookshelf", .56, .99, .016, BOOKSHELF_TOP
    back, front = DEPTH - .016, DEPTH - .016 - .292
    for name, x in (("Side_Left", (x0, x0 + t)), ("Side_Right", (x1 - t, x1))):
        box(g, name, x, (front, back), (0, top), walnut["z"], .0015)
    inner = (x0 + t, x1 - t)
    box(g, "Back", inner, (back - .006, back), (.05, top - .004), walnut["z"])
    box(g, "Kick", inner, (front + .012, front + .026), (0, .05), walnut["x"])
    levels = (.05, .30, .545)
    for z in (*levels, top - t - .004):
        box(g, "Shelf", inner, (front + .003, back - .006), (z, z + t), walnut["x"], .0015)
    covers = [material(f"Book_{c}", c, .65) for c in ("2F4A68", "8E2A2E", "D9D7CF", "3E5B49", "24262A", "B08A3C")]
    paper = material("Paper", "ECE8DC", .9)
    for level, (z, limit) in enumerate(zip(levels, (.20, .30, .25))):
        x, n = inner[0] + .008, level * 2
        while x < inner[0] + limit:
            thick, high, deep = random.uniform(.016, .034), random.uniform(.165, .212), random.uniform(.13, .17)
            y = front + .035
            base = z + t
            box(g, "Book", (x, x + thick), (y, y + deep), (base, base + high), covers[n % 6], .0015)
            box(g, "Pages", (x + .002, x + thick - .002), (y + .004, y + deep + .001), (base + .003, base + high + .0006), paper)
            x += thick + .0015
            n += 1


def build_bed():
    metal = material("Bed_Metal", "2A2B2D", .4)
    sheet = material("Sheet_White", "ECECEA", .95)
    cover = textured("Duvet_Blue_Grey", "4C6078", "566B84", (300, 300, 300), .95, detail=2)
    x0, x1 = WIDTH - .015 - .97, WIDTH - .015
    y0, y1 = DEPTH - .64 - 1.92, DEPTH - .64
    # Slim, open metal frame with nothing at the head or foot.
    rail, r = .275, .014
    for x in (x0 + r, (x0 + x1) / 2, x1 - r):
        tube("Bed", "Rail", (x, y0, rail), (x, y1, rail), r, metal)
        for y in (y0 + .02, (y0 + y1) / 2, y1 - .02):
            tube("Bed", "Leg", (x, y, 0), (x, y, rail), r, metal)
    for i in range(11):
        y = y0 + .02 + (y1 - y0 - .04) * i / 10
        tube("Bed", "Slat", (x0 + r, y, rail), (x1 - r, y, rail), .009, metal)
    top = .53
    mattress = (x0 + .015, x1 - .015), (y0 + .02, y1 - .02)
    box("Bed", "Mattress", *mattress, (rail + r, top), sheet, .045, 5)
    # Clear of the mattress, and short enough to leave the frame showing.
    duvet("Duvet", (mattress[0][0] - .03, mattress[0][1]), (mattress[1][0] - .03, mattress[1][1] - .50), top, .12, cover)
    pillow = soft_box("Bed", "Pillow", (0, 0, 0), (.70, .44, .15), sheet, 4.5, 56, .012)
    pillow.data.transform(Matrix.Translation(((x0 + x1) / 2, y1 - .27, top + .085)) @ Matrix.Rotation(math.radians(10), 4, "X"))


def build_monitor():
    shell = material("Monitor_Shell", "17181A", .4)
    screen = material("Monitor_Screen", "1F5C9C", .3, .9)
    print_ = material("Monitor_Lettering", "C9CCD0", .5)
    g, x, y, z = "Monitor", .895, DEPTH - .185, BOOKSHELF_TOP      # the bookshelf's right side, by the desk
    w, h, low = .50, .315, z + .075
    box(g, "Foot", (x - .09, x + .09), (y - .07, y + .07), (z, z + .012), shell, .004)
    before = set(bpy.data.objects)
    box(g, "Neck", (-.025, .025), (.012, .03), (z + .01, low + .12), shell, .004)
    box(g, "Panel", (-w / 2, w / 2), (-.018, .014), (low, low + h), shell, .004)
    box(g, "Display", (-w / 2 + .012, w / 2 - .012), (-.0186, -.018), (low + .026, low + h - .012), screen)
    upright = Matrix.Translation((0, -.0186, low + .008)) @ Matrix.Rotation(math.pi / 2, 4, "X")
    lettering(g, "Brand", "PHILIPS", .013, upright, print_)
    # Turned on its foot to whoever sits in the chair.
    place = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.atan2(CHAIR[0] - x, y - CHAIR[1]), 4, "Z")
    for obj in set(bpy.data.objects) - before:
        obj.matrix_world = place @ obj.matrix_world


def turned(group, name, centre, profile, mat, steps=40):
    """A round shape from its outline: (radius, height) points, bottom to top."""
    verts = [Vector(centre) + Vector((r * math.cos(a), r * math.sin(a), z))
             for r, z in profile for a in (2 * math.pi * i / steps for i in range(steps))]
    faces = [(k * steps + i, k * steps + (i + 1) % steps, (k + 1) * steps + (i + 1) % steps, (k + 1) * steps + i)
             for k in range(len(profile) - 1) for i in range(steps)]
    faces.append(tuple(range(len(verts) - steps, len(verts))))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    return add(group, name, mesh, mat, smooth=True)


def build_nest_hub():
    """A Google Nest Hub (2nd gen) in the desk's back corner, turned to the chair: 177 x 120 x 70 mm, showing one of Roger's sunsets."""
    fabric, white = textured("Hub_Fabric", "A3A5A8", "C2C4C7", (1100, 1100, 1100), .95, detail=1), material("Hub_White", "EDEDEC", .45)
    cord, glass = material("Hub_Cord", "E6E7E8", .5), pictured("Hub_Screen", ROOT / "site/assets/photography/sunset-cathedral.jpg", .3)
    g, before = "Nest_Hub", set(bpy.data.objects)
    turned(g, "Base", (0, 0, 0), [(.001, 0), (.0345, 0), (.0360, .003), (.0355, .014), (.0340, .026), (.0320, .034), (.002, .036)], fabric)
    foot = next(o for o in bpy.data.objects if o not in before)
    foot.data.transform(Matrix.Translation((0, .006, 0)) @ Matrix.Diagonal((1.95, .93, 1, 1)))
    w, h, screen = .1774, .1050, (.0775, .0415)
    round_ = [(sx * (w / 2 - .013) + .013 * math.cos(a), h / 2 + sz * (h / 2 - .013) + .013 * math.sin(a))
              for sx, sz, start in ((1, 1, 0), (-1, 1, 1), (-1, -1, 2), (1, -1, 3)) for a in (math.pi / 2 * (start + i / 5) for i in range(6))]
    n, mesh = len(round_), bpy.data.meshes.new("Frame")
    mesh.from_pydata([(x, y, z) for y in (-.0042, .0042) for x, z in round_], [],
                     [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1)), *((i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n))])
    slab = add(g, "Frame", mesh, white)
    picture = next(node for node in glass.node_tree.nodes if node.type == "TEX_IMAGE").image
    spare = max(0, 1 - picture.size[0] / picture.size[1] / (screen[0] / screen[1])) / 2       # crop to the screen's shape
    mesh = bpy.data.meshes.new("Screen")
    low, high = h / 2 - screen[1], h / 2 + screen[1]
    mesh.from_pydata([(-screen[0], -.0046, low), (screen[0], -.0046, low), (screen[0], -.0046, high), (-screen[0], -.0046, high)], [], [(0, 1, 2, 3)])
    for corner, at in zip(mesh.uv_layers.new(name="UVMap").data, ((0, spare), (1, spare), (1, 1 - spare), (0, 1 - spare))):
        corner.uv = at
    face = add(g, "Screen", mesh, glass)
    lean = Matrix.Translation((0, -.030, .024)) @ Matrix.Rotation(math.radians(-22), 4, "X")
    for obj in (slab, face):
        obj.matrix_world = lean
    tube(g, "Cord", (0, .042, .010), (.02, .080, .003), .0019, cord, 8)
    x, y = DESK_X[1] - .104, DEPTH - .110
    place = Matrix.Translation((x, y, DESK_TOP)) @ Matrix.Rotation(math.radians(-24), 4, "Z")
    for obj in set(bpy.data.objects) - before:
        obj.matrix_world = place @ obj.matrix_world


def chair_base(g, dark):
    parts = []
    parts.append(box(g, "Plate", (-.12, .12), (-.12, .12), (.385, .415), dark, .006))
    parts.append(tube(g, "Column", (0, 0, .10), (0, 0, .39), .026, dark, 20))
    for i in range(5):
        a = 2 * math.pi * i / 5 + .3
        reach = Vector((math.cos(a), math.sin(a), 0))
        parts.append(tube(g, "Spoke", Vector((0, 0, .125)), reach * .29 + Vector((0, 0, .078)), .017, dark))
        across, at = Vector((-reach.y, reach.x, 0)), reach * .29 + Vector((0, 0, .028))
        parts.append(tube(g, "Caster", at - across * .022, at + across * .022, .028, dark, 20))
        parts.append(tube(g, "Caster_Pin", at, at + Vector((0, 0, .055)), .008, dark, 8))
    return parts


def build_chair():
    leather = textured("Chair_Leather", "1B1918", "26221F", (90, 90, 90), .42, bump=.25)
    dark = material("Chair_Base", "17181A", .35)
    g, parts = "Chair", []
    seat = soft_box(g, "Seat", (0, .01, .47), (.54, .54, .13), leather, 5, 48, .006)
    front = soft_box(g, "Seat_Roll", (0, .22, .485), (.52, .15, .12), leather, 4, 40, .004)
    # Three stacked cushions make the padded executive back; it leans away from the desk (+y).
    back = [soft_box(g, "Back_Shell", (0, -.035, .33), (.55, .07, .68), leather, 6, 48)]
    for z, w, h in ((.14, .50, .25), (.35, .50, .23), (.56, .47, .23)):
        back.append(soft_box(g, "Back_Cushion", (0, .02, z), (w, .12, h), leather, 4, 44, .005))
    lean = Matrix.Translation((0, -.25, .47)) @ Matrix.Rotation(math.radians(11), 4, "X")
    for obj in back:
        obj.data.transform(lean)
    parts += [seat, front, *back]
    for side in (-1, 1):
        x = side * .30
        parts.append(soft_box(g, "Arm_Pad", (x, .0, .69), (.075, .34, .055), leather, 4, 32))
        parts.append(tube(g, "Arm_Post", (x, .12, .68), (x * .85, .13, .44), .014, dark))
        parts.append(tube(g, "Arm_Post", (x, -.12, .68), (x * .85, -.13, .44), .014, dark))
    parts += chair_base(g, dark)
    place = Matrix.Translation((*CHAIR, 0)) @ Matrix.Rotation(math.radians(-22), 4, "Z")
    for obj in parts:
        obj.data.transform(place)


def build_dresser():
    """Against the left wall, with the TV on the wall above it."""
    brown = wood("Dresser_Brown", "4A2C1B", "6B432D")
    metal = material("Dresser_Knobs", "8D8A84", .35)
    g, back, front, y0, y1, top = "Dresser", .016, .496, .55, 2.45, .84     # starts just past the door stopper
    box(g, "Body", (back, front - .02), (y0 + .01, y1 - .01), (.06, top - .022), brown["z"], .002)
    box(g, "Top", (back, front + .012), (y0, y1), (top - .022, top), brown["y"], .004)
    box(g, "Plinth", (back + .02, front - .05), (y0 + .03, y1 - .03), (0, .06), brown["y"])
    width, height = (y1 - y0 - .02) / 2, (top - .022 - .07) / 3
    for column in range(2):
        for row in range(3):
            a, z = y0 + .01 + column * width, .065 + row * height
            box(g, "Drawer", (front - .02, front), (a + .005, a + width - .005), (z + .004, z + height - .004), brown["y"], .004)
            for k in (.27, .73):
                soft_box(g, "Knob", (front + .013, a + width * k, z + height / 2), (.028, .028, .028), metal, 2, 16)


def build_tv():
    shell = material("TV_Shell", "111214", .4)
    screen = material("TV_Screen", "08090B", .12)
    print_ = material("TV_Lettering", "D4D6D9", .5)
    g, y, low, w, h = "TV", 1.50, 1.08, 1.23, .71      # 55 inches
    box(g, "Mount", (0, .045), (y - .15, y + .15), (low + .16, low + .40), shell)
    box(g, "Panel", (.045, .095), (y - w / 2, y + w / 2), (low, low + h), shell, .005)
    box(g, "Display", (.095, .0956), (y - w / 2 + .01, y + w / 2 - .01), (low + .026, low + h - .01), screen)
    facing = Matrix.Rotation(math.pi / 2, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "X")
    for text, along in (("TCL", 0), ("Roku TV", .53)):      # viewer's right is +y on this wall
        lettering(g, "Brand", text, .017, Matrix.Translation((.0956, y + along, low + .007)) @ facing, print_)


def area(name, location, target, size, energy, colour):
    data = bpy.data.lights.new(name, "AREA")
    data.shape, data.size, data.size_y, data.energy = "RECTANGLE", *size, energy
    data.color = linear(colour)[:3]
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = location
    obj.rotation_euler = (Vector(target) - Vector(location)).to_track_quat("-Z", "Y").to_euler()
    obj.visible_camera = False


def sunlight(direction, energy):
    """Low, warm sun through the windows."""
    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy, sun.angle, sun.color = energy, math.radians(.6), linear("FFBE72")[:3]
    obj = bpy.data.objects.new("Sun", sun)
    bpy.context.scene.collection.objects.link(obj)
    obj.rotation_euler = Vector(direction).to_track_quat("-Z", "Y").to_euler()
    for obj in bpy.context.scene.objects:           # the sky card must not block the sun
        if obj.get("group") == "Sky":
            obj.visible_shadow = obj.visible_diffuse = False


def light_room():
    scene = bpy.context.scene
    world = bpy.data.worlds.new("Room_World")
    scene.world = world
    world.use_nodes = True
    background = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    background.inputs[0].default_value = linear("FBF3EA")
    background.inputs[1].default_value = .6

    for i, x in enumerate(WINDOWS):
        middle, high = sum(x) / 2, (SILL + HEAD) / 2
        area(f"Window_{i}", (middle, DEPTH - .06, high), (middle, 0, high - .5), (x[1] - x[0] - .06, HEAD - SILL - .1), 13, "FFF1E0")
    area("Ceiling_Fill", (WIDTH / 2, 1.4, HEIGHT - .03), (WIDTH / 2, 1.4, 0), (1.6, 1.6), 25, "FFF6EA")
    sunlight((.30, -1, -.54), 17)


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_shell()
    build_desk()
    build_laptop()
    build_bookshelf()
    build_bed()
    build_monitor()
    build_nest_hub()
    build_chair()
    build_dresser()
    build_tv()
    light_room()


# ------------------------------------------------------------------ previews
def views():
    """What the visitor sees facing each wall: position, target, horizontal field of view."""
    x, y, z = STAND
    return {name: (STAND, (x + dx, y + dy, z - .22), 86)
            for name, (dx, dy) in {"window": (0, 1), "right": (1, 0), "door": (0, -1), "left": (-1, 0)}.items()}


def use_gpu():
    preferences = bpy.context.preferences.addons["cycles"].preferences
    preferences.compute_device_type = "METAL"
    preferences.get_devices()
    for device in preferences.devices:
        device.use = True
    bpy.context.scene.cycles.device = "GPU"


def render_views(output):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    use_gpu()
    scene.cycles.samples, scene.cycles.use_denoising = 32, True
    scene.view_settings.view_transform = "Standard"      # what the baked, unlit room will show
    scene.render.resolution_x, scene.render.resolution_y = 1280, 800
    scene.render.image_settings.file_format = "PNG"
    data = bpy.data.cameras.new("Preview")
    data.clip_start = .02
    eye = bpy.data.objects.new("Preview", data)
    scene.collection.objects.link(eye)
    scene.camera = eye
    for name, (position, target, fov) in views().items():
        eye.location, data.angle = position, math.radians(fov)
        eye.rotation_euler = (Vector(target) - Vector(position)).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(Path(output) / f"bedroom-{name}.png")
        bpy.ops.render.render(write_still=True)


# ------------------------------------------------------------------ bake and export
ROOM = ("Shell", "Window")                      # one texture for these, one for the furniture
TRIANGLES = {"Bed": 9000, "Chair": 9000}
DETAIL = {"Carpet": 1.6, "Wall_Light_Grey": .6, "Ceiling": .4}     # texture share; the rest is 1


# Where room.js stands the visitor; keep it in step. Surfaces that cannot be seen from here are dropped.
STAND = (1.7, 1.6, 1.5)


def visitor_eyes():
    for x in (-.05, .05):                       # a little around the spot, so no edge is left open
        for y in (-.05, .05):
            for z in (-.05, .05):
                yield Vector(STAND) + Vector((x, y, z))


def join_groups():
    """One mesh per furniture group, with modifiers and transforms applied."""
    scene, graph, groups = bpy.context.scene, bpy.context.evaluated_depsgraph_get(), {}
    originals = [o for o in scene.objects if o.type in ("MESH", "EMPTY")]
    for obj in originals:
        if obj.type == "MESH":
            mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(graph), depsgraph=graph)
            mesh.transform(obj.matrix_world)
            groups.setdefault(obj["group"], []).append(mesh)
    for obj in originals:
        bpy.data.objects.remove(obj)
    joined = {}
    for name, meshes in groups.items():
        bpy.ops.object.select_all(action="DESELECT")
        for mesh in meshes:
            obj = bpy.data.objects.new(name, mesh)
            scene.collection.objects.link(obj)
            obj.select_set(True)
            bpy.context.view_layer.objects.active = obj
        bpy.ops.object.join()
        joined[name] = bpy.context.view_layer.objects.active
        joined[name].name = name
    joined["Sky"].visible_shadow = joined["Sky"].visible_diffuse = False
    return joined


def drop_hidden_faces(objects):
    verts, faces = [], []
    for obj in objects.values():
        start = len(verts)
        verts += [v.co.copy() for v in obj.data.vertices]
        faces += [[start + i for i in f.vertices] for f in obj.data.polygons]
    tree, eyes = BVHTree.FromPolygons(verts, faces), list(visitor_eyes())

    def visible(mesh, face):
        facing = [e for e in eyes if (e - face.center).dot(face.normal) > 0]
        if not facing or face.area > .02:           # large faces may show past a tested point
            return bool(facing)
        for point in (face.center, *(face.center.lerp(mesh.vertices[v].co, .8) for v in face.vertices)):
            for eye in facing:
                ray = point - eye
                hit = tree.ray_cast(eye, ray.normalized(), ray.length - .0005)
                if hit[0] is None:
                    return True
        return False

    for name, obj in objects.items():
        if name in ("Window", "Sky"):               # seen through the blinds
            continue
        seen = {f.index for f in obj.data.polygons if visible(obj.data, f)}
        edge = {v for i in seen for v in obj.data.polygons[i].vertices}     # neighbours stay, so folds have no holes
        hidden = [f.index for f in obj.data.polygons if f.index not in seen and edge.isdisjoint(f.vertices)]
        work = bmesh.new()
        work.from_mesh(obj.data)
        work.faces.ensure_lookup_table()
        bmesh.ops.delete(work, geom=[work.faces[i] for i in hidden], context="FACES")
        work.to_mesh(obj.data)
        work.free()


def simplify(obj, triangles):
    count = sum(len(f.vertices) - 2 for f in obj.data.polygons)
    if count > triangles:
        bpy.context.view_layer.objects.active = obj
        obj.modifiers.new("Simplify", "DECIMATE").ratio = triangles / count
        bpy.ops.object.modifier_apply(modifier="Simplify")


def unwrap(objects):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        # The new layer takes the bake; textures already on an object keep reading the old one.
        obj.data.uv_layers.active = obj.data.uv_layers.new(name="Atlas")
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    # Without correct_aspect=False, materials with a picture (the posters) get squashed to its shape.
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0, correct_aspect=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    for obj in objects:
        uvs = obj.data.uv_layers["Atlas"].data
        for face in obj.data.polygons:
            scale = DETAIL.get(obj.data.materials[face.material_index].name.split(".")[0], 1)
            for loop in face.loop_indices:
                uvs[loop].uv *= scale
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(margin_method="FRACTION", margin=.003, shape_method="CONVEX")
    bpy.ops.object.mode_set(mode="OBJECT")


def bake(name, objects, size, samples):
    scene = bpy.context.scene
    image = bpy.data.images.new(f"Bedroom_{name}", size, size)
    for mat in {slot.material for obj in objects for slot in obj.material_slots}:
        node = mat.node_tree.nodes.new("ShaderNodeTexImage")
        node.image = image
        mat.node_tree.nodes.active = node
    scene.cycles.samples = samples
    # Bake one joined copy: separate objects would each paint their margin over their neighbours.
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        copy = obj.copy()
        copy.data = obj.data.copy()
        scene.collection.objects.link(copy)
        copy.select_set(True)
        obj.hide_render = True
    bpy.context.view_layer.objects.active = copy
    bpy.ops.object.join()
    bpy.ops.object.bake(type="COMBINED", margin=6, margin_type="EXTEND", use_clear=True)
    bpy.data.objects.remove(copy)
    for obj in objects:
        obj.hide_render = False
    # A picture wired straight to the output exports as an unlit material.
    mat = bpy.data.materials.new(f"Bedroom_{name}")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    picture, output = nodes.new("ShaderNodeTexImage"), nodes.new("ShaderNodeOutputMaterial")
    picture.image = image
    mat.node_tree.links.new(picture.outputs["Color"], output.inputs["Surface"])
    return mat


def export(path, size=2048, samples=64):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    use_gpu()
    groups = join_groups()
    drop_hidden_faces(groups)
    for name, triangles in TRIANGLES.items():
        simplify(groups[name], triangles)
    baked = []
    for name, objects in (("Room", [o for n, o in groups.items() if n in ROOM]),
                          ("Furniture", [o for n, o in groups.items() if n not in (*ROOM, "Sky", "Mirror")])):
        unwrap(objects)
        baked.append((objects, bake(name, objects, size, samples)))
    bpy.data.objects.remove(groups.pop("Sky"))      # room.js paints the sky as its background
    if "Mirror" in groups:                          # room.js draws the reflection
        groups["Mirror"].data.materials.clear()
        groups["Mirror"].data.materials.append(bpy.data.materials.new("Mirror"))
    for objects, mat in baked:                      # after both bakes, so each lights the other
        for obj in objects:
            obj.data.materials.clear()
            obj.data.materials.append(mat)
            for layer in [l.name for l in obj.data.uv_layers if l.name != "Atlas"]:
                obj.data.uv_layers.remove(obj.data.uv_layers[layer])
    bpy.ops.object.select_all(action="DESELECT")
    for obj in groups.values():
        obj.select_set(True)
    path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(path), use_selection=True, export_normals=False,
                              export_image_format="WEBP", export_image_quality=95)
    print("room:", path, path.stat().st_size, {n: sum(len(f.vertices) - 2 for f in o.data.polygons) for n, o in groups.items()})


if __name__ == "__main__":
    build()
    if "--" in sys.argv:
        render_views(sys.argv[sys.argv.index("--") + 1])
    else:
        export(ROOT / "site/assets/room/bedroom.glb")
