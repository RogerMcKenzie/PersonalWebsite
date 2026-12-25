"""Model Roger's current room from his phone video, tidied, with build-room.py's helpers.

Run from the repository root to write site/assets/room/current.glb:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python scripts/build-current-room.py
Add "-- OUTPUT_DIR" to render preview pictures there instead.

Metres, estimated from the video. x runs left to right and y toward the window, seen from the entry.
"""
import bmesh
import bpy
import importlib.util
import math
import sys
from mathutils import Matrix, Vector, noise
from mathutils.geometry import delaunay_2d_cdt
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
    # Roger's camera case, as in the video.
    case, zip_ = material("Camera_Case", "17171A", .8), material("Case_Zip", "3A3B3F", .4)
    box("Case", "Camera_Case", (.76, .96), (.16, .31), (top, top + .10), case, .025, 4)
    loop("Case", "Zip", [(.86 + u, .235 + v, top + .066) for u, v in rounded(.202, .152, 7)], .0022, zip_)
    cord("Case", "Case_Handle", [(.82, .312, top + .05), (.83, .330, top + .055), (.89, .330, top + .055), (.90, .312, top + .05)], .004, zip_)
    # Cologne, earbuds and a small photo frame.
    glass, silver = material("Cologne_Glass", "1A2230", .1), material("Silver", "B8BABD", .25)
    box("Dresser_Top", "Cologne", (1.33, 1.38), (.20, .23), (top, top + .085), glass, .005)
    box("Dresser_Top", "Cologne_Label", (1.340, 1.370), (.2300, .2304), (top + .022, top + .055), silver)
    tube("Dresser_Top", "Cologne_Cap", (1.355, .215, top + .085), (1.355, .215, top + .115), .013, glass, 20)
    soft_box("Dresser_Top", "Earbuds", (1.17, .34, top + .012), (.060, .045, .024), material("Earbuds_White", "EFEFED", .3), 5, 24)
    white, picture = material("Frame_White", "EDECE8", .5), material("Frame_Picture", "31465C", .3, .5)
    move([box("Dresser_Top", "Frame", (-.095, .095), (-.007, .007), (0, .135), white, .003),
          box("Dresser_Top", "Picture", (-.078, .078), (.007, .0076), (.017, .118), picture)],
         Matrix.Translation((.60, .14, top + .002)) @ Matrix.Rotation(math.radians(-8), 4, "Z") @ Matrix.Rotation(math.radians(10), 4, "X"))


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


class Photo:
    """One of Roger's photos, lit evenly: pixels of the original to metres on the wall, seen from the front."""
    def __init__(self, name, crop, centre, hook, scale):
        self.mat = pictured(f"Photo_{name}", Path(__file__).with_name("backpacks") / f"{name}.jpg", .9)
        self.crop, self.centre, self.hook, self.scale = crop, centre, hook, scale

    def at(self, px, py, y=0.0):                    # local x runs to the viewer's left; the hook is at z .30
        return Vector(((self.centre - px) * self.scale, y, .30 + (self.hook - py) * self.scale))

    def uv(self, p):
        px, py = self.centre - p.x / self.scale, self.hook - (p.z - .30) / self.scale
        x0, y0, x1, y1 = self.crop
        return (px - x0) / (x1 - x0), 1 - (py - y0) / (y1 - y0)


def smoothed(points):
    for _ in range(2):                              # cut the corners off twice
        points = [a.lerp(b, t) for a, b in zip(points, points[1:] + points[:1]) for t in (.25, .75)]
    return points


def depth_inside(p, outline):
    """How far p is inside the outline; 0 outside."""
    inside, nearest = False, 9
    for a, b in zip(outline, outline[1:] + outline[:1]):
        if (a.z > p.z) != (b.z > p.z) and p.x < (b.x - a.x) * (p.z - a.z) / (b.z - a.z) + a.x:
            inside = not inside
        along = b - a
        nearest = min(nearest, (p - a - along * max(0, min(1, (p - a).dot(along) / max(along.length_squared, 1e-12)))).length)
    return nearest if inside else 0


def swell(p, layers):
    """Rounded layers of padding on top of each other: (outline, height, radius of its edge)."""
    return sum(height * math.sqrt(1 - (1 - min(1, depth_inside(p, outline) / radius)) ** 2) for outline, height, radius in layers)


def relief(group, name, photo, layers, rim, step, back=.002):
    """The photo laid over its own shape. The first layer is the silhouette, standing rim off the wall."""
    flat = lambda p: Vector((p.x, p.z))
    outline = layers[0][0]
    points, edges = [flat(p) for p in outline], [(i, (i + 1) % len(outline)) for i in range(len(outline))]
    # Points in rings down each layer's slope, and no strays on it, which would ruffle its edge.
    on_slope = lambda p, but=None: any(0 < depth_inside(p, inner) < radius for inner, _, radius in layers[1:] if inner is not but)
    for inner, _, radius in layers[1:]:
        middle = sum(inner, Vector()) / len(inner)
        for inset in (0, radius * .15, radius * .45, radius):
            ring = [p + (middle - p).normalized() * inset for p in inner]
            points += [flat(p) for p in ring if depth_inside(p, outline) > step * .4 and not on_slope(p, inner)]
    xs, zs = [p.x for p in outline], [p.z for p in outline]
    row, z = 0, min(zs)
    while z < max(zs):
        x = min(xs) + (row % 2) * step / 2
        while x < max(xs):
            spot = Vector((x, 0, z))
            if depth_inside(spot, outline) > step * .5 and not on_slope(spot):
                points.append(Vector((x, z)))
            x += step
        row, z = row + 1, z + step * .87
    points, _, faces, *_ = delaunay_2d_cdt(points, edges, [list(range(len(outline)))], 1, 1e-5)
    verts = [Vector((p.x, 0, p.y)) for p in points]
    faces = [f if (verts[f[1]] - verts[f[0]]).cross(verts[f[2]] - verts[f[0]]).y > 0 else f[::-1] for f in map(list, faces)]
    used = {(f[i], f[(i + 1) % 3]) for f in faces for i in range(3)}
    border = [e for e in used if e[::-1] not in used]
    middle = sum(outline, Vector()) / len(outline)
    uvs = [photo.uv(p) for p in verts]
    for i in {i for e in border for i in e}:        # keep the wall behind out of the picture's edge
        uvs[i] = photo.uv(verts[i].lerp(middle, .035))
    for p in verts:
        p.y = rim + swell(Vector((p.x, 0, p.z)), layers)
    walls = {}
    for a, b in border:                             # the sides, back to the wall
        for i in (a, b):
            if i not in walls:
                walls[i] = len(verts)
                verts.append(Vector((verts[i].x, back, verts[i].z)))
                uvs.append(uvs[i])
        faces.append([b, a, walls[a], walls[b]])
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    layer = mesh.uv_layers.new(name="UVMap").data
    for loop_ in mesh.loops:
        layer[loop_.index].uv = uvs[loop_.vertex_index]
    return room.add(group, name, mesh, photo.mat, smooth=True)


def ribbon(group, name, points, width, mat, thick=.002):
    """Flat webbing that faces the room."""
    points = [Vector(p) for p in points]
    verts, n = [], len(points)
    for i, p in enumerate(points):
        along = points[min(i + 1, n - 1)] - points[max(i - 1, 0)]
        side = Vector((along.z, 0, -along.x)).normalized() * width / 2
        verts += [p - side, p + side, p + side + Vector((0, thick, 0)), p - side + Vector((0, thick, 0))]
    faces = [(k * 4 + i, k * 4 + (i + 1) % 4, k * 4 + 4 + (i + 1) % 4, k * 4 + 4 + i) for k in range(n - 1) for i in range(4)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], [*faces, (3, 2, 1, 0), tuple(range(4 * n - 4, 4 * n))])
    mesh.update()
    work = bmesh.new()
    work.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(work, faces=work.faces)
    work.to_mesh(mesh)
    work.free()
    return room.add(group, name, mesh, mat)


def wall_hook(group):
    """Brushed steel plate with a round peg, stuck to the wall."""
    plate, peg = material("Hook_Plate", "8A8784", .35), material("Hook_Peg", "C9C8C6", .25)
    return [box(group, "Hook_Plate", (-.0195, .0195), (0, .002), (.278, .321), plate, .004),
            tube(group, "Hook_Peg", (0, .002, .30), (0, .034, .30), .0065, peg, 20)]


def build_dark_backpack(matrix):
    """Roger's Case Logic backpack, by the posters."""
    g, photo = "Backpack_Dark", Photo("case-logic", (0, 0, 1500, 2000), 645, 200, .000298)
    shape = lambda px: smoothed([photo.at(*p) for p in px])
    body = shape([(650, 338), (580, 348), (500, 375), (420, 413), (367, 440), (280, 520), (213, 627), (180, 740), (167, 900), (156, 1073),
                  (153, 1240), (136, 1253), (127, 1300), (129, 1413), (160, 1553), (213, 1700), (253, 1767), (320, 1847), (407, 1887), (573, 1907),
                  (767, 1913), (907, 1880), (1027, 1840), (1107, 1783), (1147, 1713), (1213, 1593), (1253, 1480), (1256, 1240), (1237, 1227),
                  (1229, 1127), (1220, 1007), (1200, 913), (1147, 767), (1100, 607), (1053, 513), (1000, 447), (880, 380), (800, 355), (707, 337)])
    front = shape([(249, 727), (253, 673), (293, 600), (360, 547), (480, 524), (640, 520), (800, 533), (933, 547), (1013, 580), (1080, 660),
                   (1089, 767), (1093, 953), (1089, 1220), (1100, 1593), (1100, 1787), (1040, 1827), (880, 1873), (587, 1887), (387, 1873),
                   (280, 1813), (260, 1740), (269, 1593), (253, 1247), (247, 900)])
    foot = shape([(262, 1600), (520, 1622), (760, 1600), (1100, 1592), (1100, 1787), (1040, 1827), (880, 1873), (587, 1887), (387, 1873), (280, 1813)])
    web = material("Backpack_Dark_Web", "17181A", .85)
    parts = [relief(g, "Body", photo, [(body, .070, .055), (front, .050, .022), (foot, .012, .03)], .035, .0095), *wall_hook(g)]
    parts.append(ribbon(g, "Handle", [photo.at(x, y, d) for x, y, d in ((570, 365, .060), (598, 275, .040), (620, 210, .027), (641, 184, .024),
                                                                      (664, 205, .027), (704, 275, .040), (768, 365, .060))], .015, web))
    for x, top in ((486, 1880), (1000, 1835)):
        parts.append(ribbon(g, "Strap", [photo.at(x, top, .050), photo.at(x + 4, 1960, .026), photo.at(x, 2080, .012), photo.at(x + 6, 2200, .008)], .016, web))
    move(parts, matrix)


def build_grey_backpack(matrix):
    """Roger's North Face backpack, with the gator and the orange monster hanging from its zips."""
    g, photo = "Backpack_Grey", Photo("north-face", (0, 0, 1500, 2000), 685, 325, .000305)
    shape = lambda px, of=photo: smoothed([of.at(*p) for p in px])
    body = shape([(553, 420), (673, 411), (727, 392), (793, 400), (873, 440), (1007, 509), (1073, 587), (1113, 667), (1147, 853), (1151, 947),
                  (1143, 1133), (1153, 1287), (1177, 1287), (1236, 1387), (1220, 1420), (1180, 1447), (1153, 1547), (1133, 1613), (1100, 1680),
                  (1093, 1747), (1047, 1787), (953, 1867), (873, 1920), (787, 1975), (690, 1992), (580, 1975), (487, 1920), (407, 1813), (340, 1707),
                  (287, 1587), (247, 1480), (207, 1400), (191, 1333), (240, 1287), (240, 1133), (244, 947), (257, 787), (293, 627), (320, 573),
                  (393, 493), (487, 440)])
    middle = shape([(380, 640), (420, 520), (513, 453), (593, 440), (720, 455), (873, 487), (980, 600), (1033, 760), (1073, 947), (1073, 1100),
                    (1040, 1250), (1030, 1600), (980, 1775), (767, 1868), (553, 1830), (440, 1540), (380, 1250), (347, 1000), (350, 800)])
    front = shape([(353, 853), (407, 800), (487, 771), (580, 767), (807, 767), (900, 787), (980, 840), (1027, 920), (1040, 1053), (1027, 1213),
                   (1020, 1400), (1013, 1600), (980, 1773), (873, 1833), (767, 1867), (647, 1860), (553, 1827), (487, 1773), (440, 1533),
                   (400, 1307), (380, 1120), (347, 1000)])
    layers = [(body, .062, .055), (middle, .035, .03), (front, .040, .04)]
    cloth = material("Backpack_Grey_Web", "7C7C80", .9)
    parts = [relief(g, "Body", photo, layers, .035, .0095), *wall_hook(g)]
    for name, px in (("Pad_Left", [(250, 1375), (180, 1420), (100, 1500), (50, 1585), (58, 1628), (105, 1632), (190, 1580), (270, 1520)]),
                     ("Pad_Right", [(1165, 1430), (1225, 1440), (1270, 1530), (1293, 1600), (1283, 1620), (1240, 1605), (1160, 1555), (1120, 1520)])):
        parts.append(relief(g, name, photo, [(shape(px), .018, .015)], .012, .016))
    parts.append(cord(g, "Handle", [photo.at(x, y, d) for x, y, d in ((505, 450, .060), (565, 372, .045), (628, 300, .036), (685, 252, .032),
                                                                    (742, 300, .036), (800, 372, .045), (868, 450, .060))], .0088, cloth))
    for loop_px in (((245, 1560), (258, 1680), (232, 1770), (180, 1797), (135, 1760), (118, 1690), (150, 1590)),
                    ((1110, 1660), (1128, 1730), (1168, 1772), (1200, 1768), (1212, 1700), (1190, 1590))):
        parts.append(ribbon(g, "Strap", [photo.at(x, y, .016) for x, y in loop_px], .007, cloth))
    for tail in (((165, 1590), (172, 1700), (160, 1830), (152, 1960)), ((1180, 1580), (1200, 1700), (1200, 1820), (1222, 1955))):
        parts.append(ribbon(g, "Strap", [photo.at(x, y, .008) for x, y in tail], .013, cloth))
    black = material("Buckle_Black", "161719", .5)
    parts.append(ribbon(g, "Strap", [photo.at(955, 1850, .040), photo.at(950, 1905, .020)], .010, cloth))
    parts += [box(g, "Buckle", sorted(photo.at(x, 0).x for x in span), (.010, .020), sorted(photo.at(0, y).z for y in (1905, 1945)), black, .003)
              for span in ((905, 968), (971, 1030))]

    # Each plush hangs from its highest point, resting on the bag's fullest part behind it.
    gator = Photo("gator", (440, 140, 800, 750), 645 + (685 - 650) / .598, 153 - (592 - 325) / .598, .000305 * .598)
    monster = Photo("monster", (660, 1030, 950, 1370), 685, 325, .000305)
    toys = (("Gator", gator, .012, [(590, 200), (600, 172), (625, 156), (655, 154), (682, 165), (700, 190), (710, 212), (727, 226), (732, 250), (731, 300),
                                    (722, 345), (712, 395), (722, 418), (755, 413), (770, 425), (771, 470), (762, 490), (745, 500), (753, 528), (748, 550),
                                    (737, 562), (736, 620), (728, 662), (716, 700), (700, 733), (672, 733), (655, 712), (632, 708), (612, 718), (598, 731),
                                    (572, 734), (553, 725), (549, 705), (556, 675), (551, 640), (547, 590), (536, 578), (538, 535), (522, 530), (506, 545),
                                    (485, 554), (468, 548), (462, 525), (468, 500), (480, 480), (495, 466), (500, 456), (530, 446), (555, 435), (558, 405),
                                    (548, 380), (535, 350), (518, 305), (510, 275), (512, 245), (527, 226), (552, 214), (585, 211)]),
            ("Monster", monster, .020, [(783, 1052), (745, 1065), (722, 1082), (707, 1112), (697, 1150), (690, 1190), (681, 1230), (690, 1265), (702, 1300),
                                        (715, 1322), (736, 1335), (758, 1332), (778, 1318), (793, 1316), (806, 1332), (830, 1347), (855, 1349), (876, 1336),
                                        (884, 1310), (886, 1275), (893, 1252), (913, 1242), (927, 1222), (927, 1197), (912, 1182), (893, 1180), (891, 1140),
                                        (886, 1100), (873, 1076), (850, 1062), (812, 1054)]))
    for name, picture, radius, px in toys:
        outline = shape(px, picture)
        rest = .035 + max(swell(p.lerp(sum(outline, Vector()) / len(outline), .5), layers) for p in outline) - .004
        toy = relief("Keychain", name, picture, [(outline, .026, radius)], .010, .0065)
        parts.append(toy)
        toy.data.transform(Matrix.Translation((0, rest, 0)))
    parts.append(cord("Keychain", "Cord", [photo.at(776, 1022, rest - .004), photo.at(780, 1056, rest + .014)], .0012, material("Cord_White", "E4E3DE", .7)))
    move(parts, matrix)


def build_posters():
    """Roger's own posters, from his video of the wall with their lettering reset. The artwork is by Michael Kreiser."""
    for name, y in (("because-the-internet", .81), ("through-the-wire", .31)):
        mat = pictured(f"Poster_{name}", Path(__file__).with_name("posters") / f"{name}.jpg", .6)
        x, half, low, high = WIDTH - .003, .203, .975, 1.585          # 16 x 24 inches
        poster = sheet("Posters", "Poster", [(x, y + half, low), (x, y - half, low), (x, y - half, high), (x, y + half, high)], mat)
        for corner, at in zip(poster.data.uv_layers.new(name="UVMap").data, ((0, 0), (1, 0), (1, 1), (0, 1))):
            corner.uv = at


class Rack_Photo:
    """Roger's photo of the rack. Each shoe takes its heel and side from pixels of the original, 40 across and 480 down from its corner."""
    @staticmethod
    def uv(px):
        return (px[0] - 40) / 1420, 1 - (px[1] - 480) / 1000


def between(table, at):
    """Straight-line lookup in (position, value) pairs; values are numbers or tuples."""
    for (a, low), (b, high) in zip(table, table[1:]):
        if at <= b:
            t = max(0, (at - a) / (b - a))
            return tuple(l + (h - l) * t for l, h in zip(low, high)) if isinstance(low, tuple) else low + (high - low) * t
    return table[-1][1]


def half_outline(points, count):
    """Evenly spaced points along one side of a sole, heel to toe, with how far along each is."""
    path = [Vector(p) for p in points]
    for _ in range(2):
        path = [path[0]] + [a.lerp(b, t) for a, b in zip(path, path[1:]) for t in (.25, .75)] + [path[-1]]
    far = [0]
    for a, b in zip(path, path[1:]):
        far.append(far[-1] + (b - a).length)
    along = [far[-1] * (i / count) ** 1.25 for i in range(count + 1)]      # finer round the heel, which faces the room
    return [(a, *between([(f, tuple(p)) for f, p in zip(far, path)], a)) for a in along]


def face_out(mesh, faces):
    """Turn a mesh right side out, judged by its first few faces: the export drops whatever faces away."""
    middle = sum((v.co for v in mesh.vertices), Vector()) / len(mesh.vertices)
    if sum((f.center - middle).dot(f.normal) * f.area for f in mesh.polygons[:faces]) < 0:
        mesh.flip_normals()


def place_shoe(cy, z, turn, front=2.738):
    """Heel to the room, toe to the wall. Local x runs heel to toe and y to the viewer's right."""
    return (Matrix.Translation((front, cy, z)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
            @ Matrix(((1, 0, 0, 0), (0, -1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))))


def build_shoe(matrix, outline, height, opening, rows, heel, side, skin, lining, collar, count=20):
    """One hollow shoe. `rows` go up from the ground: (height or share of the upper, width, photo row).
    `heel` and `side` hold photo pixels for those rows, by distance from the middle of the heel."""
    half = half_outline(outline, count)
    ring = [(-a, x, -y) for a, x, y in reversed(half[1:-1])] + half      # left toe, round the heel, to the right toe
    sole = next(z for z, _, r in rows if r == 1)
    verts, levels = [], []
    def add(level):
        levels.append(len(verts))
        verts.extend(level)
    for tall, wide, _ in rows:
        level = []
        for a, x, y in ring:
            top = between(height, x)
            up = max(0, tall - 1) if tall >= 1 else 0
            z = tall if tall < 1 else sole + (top - sole) * up
            shut = 1 - (1 - between(opening, x)) * up ** 2.2          # leans in to the foot, or closes over the toes
            level.append(Vector((x + .010 * up * max(0, 1 - x / .05) - max(0, x - .20) * .75 * up ** 2, y * wide * shut, z)))
        add(level)
    rim = verts[levels[-1]:]
    for lift, inward in ((.0035, .12), (.0015, .24), (-.022, .30), (-.050, .34)):        # over the padded edge and down inside
        add([Vector((p.x + (.09 - p.x) * inward * .35, p.y * (1 - inward), p.z + lift)) for p in rim])
    n = len(ring)
    mesh = bpy.data.meshes.new("Shoe")
    faces = [(l + i, l + (i + 1) % n, m + (i + 1) % n, m + i) for l, m in zip(levels, levels[1:]) for i in range(n)]
    bottom = levels[-1]
    faces.append(tuple(range(bottom, bottom + n)))                       # the insole
    mesh.from_pydata(verts, [], faces)
    mirrored = [f.index for f in mesh.polygons]
    layer = mesh.uv_layers.new(name="UVMap").data
    corner = heel[-1][0]
    for face in mesh.polygons:
        level, i = divmod(face.index, n)
        face.use_smooth = True
        face.material_index = 0 if level < len(rows) - 1 else 2 if level < len(rows) + 1 else 1
        if face.material_index:
            continue
        middle = (ring[i][0] + ring[(i + 1) % n][0]) / 2 if i < n - 1 else ring[0][0]
        for loop_ in face.loop_indices:
            v = mesh.loops[loop_].vertex_index
            row, k = divmod(v, n)
            a = ring[k][0]
            columns = heel if abs(middle) < corner else side
            a = max(-corner, min(corner, a)) if abs(middle) < corner else max(corner, abs(a))
            r = rows[row][2]
            pixels = between(columns, a)
            low, high = int(r), min(int(r) + 1, len(pixels) // 2 - 1)
            px = [pixels[low * 2 + c] + (pixels[high * 2 + c] - pixels[low * 2 + c]) * (r - low) for c in (0, 1)]
            layer[loop_].uv = Rack_Photo.uv(px)
    obj = room.add("Shoes", "Shoe", mesh, skin)
    mesh.materials.append(lining)
    mesh.materials.append(collar)
    mesh.transform(matrix)
    face_out(mesh, 4 * n)
    return obj


SNEAKER = [(0, 0), (.002, .020), (.012, .034), (.040, .0385), (.085, .037), (.135, .037), (.185, .044), (.230, .047), (.265, .038), (.288, .020), (.294, 0)]
BOOT = [(0, 0), (.002, .022), (.012, .036), (.040, .042), (.090, .041), (.140, .042), (.190, .049), (.235, .050), (.268, .041), (.290, .021), (.296, 0)]
CLOG = [(0, 0), (.002, .018), (.014, .031), (.045, .037), (.095, .036), (.145, .040), (.195, .050), (.235, .052), (.264, .044), (.282, .024), (.288, 0)]


def build_shoes():
    """What stands on the rack in Roger's photo, and his beige Birkenstocks beside the boots."""
    skin = pictured("Shoe_Photo", Path(__file__).with_name("shoes") / "rack.jpg", .75)
    crop = lambda points: tuple(c for x, y in points for c in (x / .9356 + 36, (y - 410) / .9356 + 490))
    boots = lambda points: tuple(c for point in points for c in point)
    # Ground, top of the sole, middle, upper part, collar; read off the photo's own shoes.
    burgundy = dict(heel=[(-.036, crop([(282, 835), (277, 765), (280, 690), (281, 620), (284, 550)])), (0, crop([(352, 856), (347, 790), (346, 705), (343, 625), (338, 535)])),
                          (.036, crop([(430, 860), (420, 780), (425, 692), (430, 622), (425, 552)]))],
                    side=[(.036, crop([(436, 858), (424, 776), (430, 690), (436, 622), (432, 560)])), (.075, crop([(500, 828), (490, 748), (500, 675), (500, 612), (498, 560)])),
                          (.130, crop([(546, 775), (543, 702), (552, 640), (552, 582), (532, 490)])), (.200, crop([(588, 700), (584, 655), (586, 612), (580, 560), (552, 480)]))])
    silver = dict(heel=[(-.036, crop([(772, 828), (762, 748), (768, 685), (776, 625), (790, 560)])), (0, crop([(885, 858), (890, 778), (890, 708), (895, 642), (900, 572)])),
                        (.036, crop([(988, 822), (996, 745), (998, 662), (992, 592), (984, 552)]))],
                  side=[(.036, crop([(772, 828), (762, 748), (768, 685), (776, 625), (790, 560)])), (.070, crop([(753, 800), (750, 722), (758, 655), (768, 606), (792, 550)])),
                        (.140, crop([(738, 688), (738, 650), (744, 614), (756, 570), (800, 492)]))])
    tan = dict(heel=[(-.040, boots([(830, 1392), (832, 1347), (852, 1250), (876, 1118), (858, 1030)])), (0, boots([(935, 1440), (937, 1388), (942, 1270), (950, 1163), (975, 1088)])),
                     (.040, boots([(1003, 1402), (1014, 1350), (1015, 1240), (1018, 1150), (1055, 1065)]))],
               side=[(.040, boots([(830, 1392), (832, 1347), (852, 1250), (870, 1118), (858, 1030)])), (.130, boots([(821, 1345), (823, 1305), (825, 1215), (824, 1095), (850, 1022)]))])
    sneaker = dict(outline=SNEAKER, height=[(0, .100), (.03, .097), (.07, .086), (.11, .092), (.135, .098), (.17, .080), (.21, .062), (.26, .046), (.30, .034)],
                   opening=[(0, .72), (.02, .74), (.09, .70), (.13, .52), (.17, .18), (.20, 0)],
                   rows=[(0, .96, 0), (.010, 1.03, .3), (.022, 1.04, .7), (.033, 1.0, 1), (1.02, .95, 1.05), (1.18, .95, 1.55), (1.38, .97, 2.1), (1.60, 1, 2.75), (1.82, 1, 3.4), (2.0, 1, 4)])
    boot = dict(outline=BOOT, height=[(0, .146), (.04, .150), (.09, .158), (.125, .158), (.15, .118), (.19, .084), (.24, .064), (.30, .048)],
                opening=[(0, .90), (.02, .92), (.09, .88), (.125, .66), (.16, .22), (.19, 0)],
                rows=[(0, .99, 0), (.012, 1.03, .4), (.028, 1.03, .9), (.030, .99, 1), (1.02, .96, 1.05), (1.20, .97, 1.5), (1.42, .97, 2.1), (1.60, .98, 2.7), (1.68, .98, 3), (1.72, 1.04, 3.15), (1.88, 1.06, 3.6), (2.0, 1, 4)])
    cream, grey, brown = material("Shoe_Lining_Cream", "B9B2A6", .9), material("Shoe_Lining_Grey", "B4B5B8", .9), material("Boot_Lining", "2A221E", .8)
    for look, shape, lining, collar, z, places in (
            (burgundy, sneaker, cream, material("Shoe_Collar_Cream", "D9D3C8", .9), .2665, ((1.428, 3), (1.318, 2))),
            (silver, sneaker, grey, material("Shoe_Collar_Grey", "D3D4D7", .9), .2665, ((1.095, -2), (.968, -4))),
            (tan, boot, brown, material("Boot_Collar", "2E2622", .6), .0665, ((1.130, 1), (1.012, -2)))):
        for cy, turn in places:
            build_shoe(place_shoe(cy, z, turn), **shape, **look, skin=skin, lining=lining, collar=collar)
    lace = {"cream": material("Lace_Cream", "DDD8CC", .9), "white": material("Lace_White", "E2E2E4", .9), "tan": material("Lace_Tan", "A8702E", .9)}
    for name, (cy, turn), z, high in (("cream", (1.428, 3), .2665, .104), ("cream", (1.318, 2), .2665, .104), ("white", (1.095, -2), .2665, .106), ("white", (.968, -4), .2665, .106)):
        for path in ([(.135, 0, high - .004), (.115, .018, high + .012), (.090, .030, high + .006), (.105, .012, high - .002), (.135, 0, high - .004)],
                     [(.135, 0, high - .004), (.118, -.020, high + .010), (.095, -.034, high + .002), (.112, -.012, high - .004), (.135, 0, high - .004)],
                     [(.145, -.020, high - .010), (.145, 0, high - .002), (.145, .020, high - .010)]):
            move([cord("Shoes", "Lace", path, .0022, lace[name])], place_shoe(cy, z, turn))
    for cy, turn in ((1.385, 2), (1.265, -1)):
        build_clog(place_shoe(cy, .0665, turn))


def build_clog(matrix):
    """A Birkenstock Boston: suede over the toes with one buckled strap, open at the heel, on a cork footbed."""
    suede, footbed = room.textured("Clog_Suede", "B79C78", "C9B08C", (220, 220, 220), .95, detail=2), room.textured("Clog_Footbed", "C2A57C", "D0B68F", (160, 160, 160), .95, detail=2)
    cork, tread, brass = room.textured("Clog_Cork", "8A6038", "B58A58", (420, 420, 420), .9, detail=3), material("Clog_Tread", "2F2824", .85), material("Clog_Buckle", "A8905E", .3)
    half = half_outline(CLOG, 18)
    ring = [(x, -y) for _, x, y in reversed(half[1:-1])] + [(x, y) for _, x, y in half]
    n, parts = len(ring), []

    def band(name, levels, mat, cap=False):
        verts = [Vector((.13 + (x - .13) * wide, y * wide, z if not callable(z) else z(x))) for z, wide in levels for x, y in ring]
        faces = [(l * n + i, l * n + (i + 1) % n, l * n + n + (i + 1) % n, l * n + n + i) for l in range(len(levels) - 1) for i in range(n)]
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(verts, [], faces + ([tuple(range(len(verts) - n, len(verts)))] if cap else []))
        parts.append(room.add("Shoes", name, mesh, mat, smooth=True))

    band("Clog_Tread", [(0, .98), (.004, 1.0), (.011, 1.0)], tread)
    band("Clog_Cork", [(.011, 1.0), (.022, .985), (.034, .975)], cork)
    cup = lambda x: .036 + .010 * max(0, 1 - x / .07)               # the raised edge round the heel
    band("Clog_Footbed", [(.034, .975), (cup, .965), (cup, .93), (lambda x: cup(x) - .006, .85), (.031, .70)], footbed, cap=True)

    def arch(x, turn, out=0):
        wide = between([(px, y) for _, px, y in half], x) * .985 + out
        tall = between([(.10, .064), (.13, .070), (.17, .063), (.21, .049), (.25, .032), (.28, .014), (.288, .006)], x) + out
        return Vector((x, -math.cos(turn) * wide, .030 + math.sin(turn) ** .8 * tall))

    def shell(name, xs, mat, out):
        across = 16
        verts = [arch(x(j / across) if callable(x) else x, math.pi * j / across, o) for o in (out, out - .0025) for x in xs for j in range(across + 1)]
        rows, wide = len(xs), across + 1
        faces = [(r * wide + j, r * wide + j + 1, r * wide + wide + j + 1, r * wide + wide + j) for r in range(rows - 1) for j in range(across)]
        faces += [tuple(reversed([rows * wide + v for v in f])) for f in faces]
        faces += [(j + 1, j, rows * wide + j, rows * wide + j + 1) for j in range(across)]
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(verts, [], faces)
        parts.append(room.add("Shoes", name, mesh, mat, smooth=True))

    edge = lambda t: .118 - .020 * math.sin(math.pi * t)             # the opening curves back over the instep
    shell("Clog_Upper", [edge, .135, .155, .175, .195, .215, .235, .252, .266, .278, .286], suede, 0)
    shell("Clog_Strap", [.128, .140, .152], suede, .0035)
    for turn in (.95,):                                              # the pin buckle, on the outer side
        at, up = arch(.140, turn, .006), (arch(.140, turn, .02) - arch(.140, turn)).normalized()
        across = (arch(.140, turn + .2) - arch(.140, turn - .2)).normalized()
        corners = [at + Vector((.011 * a, 0, 0)) + across * .010 * b + up * .001 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        parts.append(loop("Shoes", "Clog_Buckle", corners, .0016, brass))
        parts.append(tube("Shoes", "Clog_Buckle", at - across * .010 + up * .0015, at + across * .010 + up * .0015, .0012, brass, 8))
    move(parts, matrix)
    for obj in parts:
        if obj.name.startswith(("Clog_Tread", "Clog_Cork", "Clog_Footbed")):
            face_out(obj.data, n)
        elif obj.name.startswith(("Clog_Upper", "Clog_Strap")):
            face_out(obj.data, len(obj.data.polygons) // 3)


def build_rack():
    metal = material("Rack_Metal", "18181A", .45)
    g, x, y, top = "Rack", (2.73, 3.02), (.90, 1.50), .47
    box(g, "Top", (x[0] - .006, x[1] + .006), (y[0] - .006, y[1] + .006), (top - .018, top), room.wood("Rack_Oak", "A98A66", "C2A27B")["y"], .002)
    for px in x:
        box(g, "Apron", (px - .009, px + .009), y, (top - .040, top - .018), metal, .001)
        for py in y:
            box(g, "Leg", (px - .009, px + .009), (py - .009, py + .009), (.006, top - .018), metal, .001)
            tube(g, "Foot", (px, py, 0), (px, py, .008), .013, metal)
    for py in y:
        box(g, "Apron", x, (py - .009, py + .009), (top - .040, top - .018), metal, .001)
    for z in (.054, .254):                          # wire shelves
        for px in x:
            box(g, "Rail", (px - .006, px + .006), y, (z, z + .012), metal)
        for py in y:
            box(g, "Rail", x, (py - .006, py + .006), (z, z + .012), metal)
        box(g, "Rail", x, (sum(y) / 2 - .003, sum(y) / 2 + .003), (z + .003, z + .009), metal)
        for i in range(1, 9):
            px = x[0] + i * (x[1] - x[0]) / 9
            box(g, "Wire", (px - .0015, px + .0015), y, (z + .009, z + .012), metal)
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
    seam, white = material("Fridge_Seam", "060606", .8), material("Fridge_Hinge", "E4E4E2", .5)
    g, y, top = "Fridge", (CLOSET_END + .04, CLOSET_END + .52), .84
    box(g, "Body", (NOOK + .04, -.13), y, (.02, top), black, .006)
    box(g, "Seam", (-.13, -.122), (y[0] + .01, y[1] - .01), (.05, top - .01), seam)
    box(g, "Door", (-.122, -.075), y, (.05, top - .045), black, .010, 3)
    box(g, "Handle", (-.122, -.088), y, (top - .035, top - .002), black, .006)
    box(g, "Handle_Recess", (-.120, -.080), (y[0] + .012, y[1] - .012), (top - .046, top - .034), seam)
    box(g, "Badge", (-.0752, -.0744), (y[0] + .20, y[0] + .28), (top - .088, top - .074), material("Fridge_Badge", "9EA1A5", .3), .0003)
    for at in (y[0] + .004, y[1] - .034):
        box(g, "Hinge", (-.128, -.082), (at, at + .030), (top - .001, top + .006), white, .002)
    for i in range(5):
        box(g, "Kick_Vent", (-.1295, -.1285), (y[0] + .05, y[1] - .05), (.024 + i * .005, .026 + i * .005), seam)
    for x in (NOOK + .07, -.16):
        for at in (y[0] + .04, y[1] - .04):
            tube(g, "Foot", (x, at, 0), (x, at, .022), .016, seam, 16)
    # Vitamins, lined up rather than scattered.
    caps = {c: material(f"Cap_{c}", c, .5) for c in ("6CC04A", "E9B92E", "F1EEE6", "E58FB0", "2A2B2E")}
    amber, clear, label = material("Pill_Amber", "5A3418", .3), material("Pill_White", "EDECE8", .4), material("Pill_Label", "D8D6CC", .6)
    for i, (cap, body, height) in enumerate((("6CC04A", clear, .115), ("E9B92E", amber, .100), ("E58FB0", clear, .120),
                                             ("2A2B2E", amber, .095), ("F1EEE6", clear, .105), ("2A2B2E", amber, .100))):
        c = (NOOK + .13 + .095 * (i // 3), y[0] + .11 + .085 * (i % 3), top)
        tube("Vitamins", "Bottle", c, (c[0], c[1], top + height * .74), .030, body, 28)
        tube("Vitamins", "Label", (c[0], c[1], top + height * .16), (c[0], c[1], top + height * .60), .0304, label, 28)
        tube("Vitamins", "Stripe", (c[0], c[1], top + height * .46), (c[0], c[1], top + height * .54), .0307, caps[cap], 28)
        tube("Vitamins", "Shoulder", (c[0], c[1], top + height * .74), (c[0], c[1], top + height * .78), .024, body, 24)
        tube("Vitamins", "Cap", (c[0], c[1], top + height * .78), (c[0], c[1], top + height), .026, caps[cap], 28)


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
    # A few things on the shelves.
    box("Lamp_Shelves", "Small_Box", (x - .07, x + .03), (y - .05, y + .05), (1.05, 1.085), material("Small_Box", "2C3138", .6), .003)
    bowl = material("Bowl", "E6E4DE", .5)
    tube("Lamp_Shelves", "Bowl", (x, y, .79), (x, y, .82), .060, bowl, 32)
    loop("Lamp_Shelves", "Bowl_Rim", [(x + u, y + v, .822) for u, v in rounded(.150, .150, 2)], .006, bowl)
    paper = material("Book_Paper", "E9E5DA", .9)
    for i, colour in enumerate(("8E2A2E", "D8D4C8", "2F4A68")):
        z = .46 + i * .024
        box("Lamp_Shelves", "Book", (x - .095 + i * .008, x + .085), (y - .070, y + .065 - i * .006), (z, z + .022), material(f"Lamp_Book_{colour}", colour, .6), .001)
        box("Lamp_Shelves", "Pages", (x - .092 + i * .008, x + .0855), (y - .0705, y + .062 - i * .006), (z + .003, z + .019), paper)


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
    build_grey_backpack(Matrix.Translation((1.63, 0, 1.22)))
    build_dark_backpack(Matrix.Translation((WIDTH, 1.26, 1.18)) @ Matrix.Rotation(math.pi / 2, 4, "Z"))
    build_posters()
    build_rack()
    build_shoes()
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
room.TRIANGLES = {"Bed": 9000, "Shoes": 12000, "Chair": 6500, "Backpack_Grey": 5200, "Backpack_Dark": 4200,
                  "Laptop": 2600, "Fan": 2200, "Purifier": 1400, "Keychain": 2200}
room.DETAIL = {"Floor_Planks": 1.5, "Wall_Warm_White": .5, "Ceiling": .35, "White_Paint": .7,
               "Poster_because-the-internet": 5, "Poster_through-the-wire": 5,
               "Photo_case-logic": 4, "Photo_north-face": 4, "Photo_gator": 5, "Photo_monster": 5, "Shoe_Photo": 6, "Clog_Cork": 3, "Clog_Suede": 2, "Clog_Footbed": 2}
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
