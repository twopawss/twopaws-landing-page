"""Small clay props used as decoration on the light sections of the site.

Renders each prop on a transparent background:
  <out_dir>/prop-paw.webp, prop-bone.webp, prop-ball.webp, prop-bowl.webp,
  and for /claus: prop-letter.webp, prop-gift.webp, prop-heart.webp

Run headless (on Windows with the Store build, call blender-launcher.exe with the same arguments):
  /Applications/Blender.app/Contents/MacOS/Blender -b -P blender/clay_props.py -- <out_dir> [samples] [size_px] [only,these,props]
"""
import bpy, sys, os
from math import radians, cos, sin, pi, sqrt

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT_DIR = argv[0] if argv else "//"
SAMPLES = int(argv[1]) if len(argv) > 1 else 96
SIZE = int(argv[2]) if len(argv) > 2 else 640

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def lin(c):
    return ((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92


def hexrgb(h):
    h = h.lstrip("#")
    return tuple(lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)) + (1.0,)


def clay(hexcol):
    """Matte clay with a faint hand-made surface."""
    m = bpy.data.materials.new(hexcol)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = hexrgb(hexcol)
    b.inputs["Roughness"].default_value = 0.8
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 30
    noise.inputs["Detail"].default_value = 4
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.07
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


PURPLE, YELLOW, PINK, WHITE, ORANGE = clay("#783F6A"), clay("#FEC329"), clay("#DF93C0"), clay("#FFFFFF"), clay("#E79A12")


def finish(o, mat):
    o.data.materials.append(mat)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def ball(mat, loc, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, location=loc)
    o = bpy.context.object
    o.scale = scale if isinstance(scale, tuple) else (scale,) * 3
    return finish(o, mat)


def cyl(mat, loc, r, depth, rot=(0, 0, 0), r2=None, bevel=0.0):
    kw = dict(vertices=96, depth=depth, location=loc, rotation=[radians(a) for a in rot])
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(radius=r, **kw)
    else:
        bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=r2, **kw)
    o = finish(bpy.context.object, mat)
    if bevel:
        mod = o.modifiers.new("bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 8
        mod.limit_method = "ANGLE"
        mod.angle_limit = radians(40)
    return o


def torus(mat, loc, R, r, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=96, minor_segments=24,
                                     location=loc, rotation=[radians(a) for a in rot])
    return finish(bpy.context.object, mat)


def group(name, objs, rot=(0, 0, 0)):
    e = bpy.data.objects.new(name, None)
    scene.collection.objects.link(e)
    for o in objs:
        o.parent = e
    e.rotation_euler = [radians(a) for a in rot]
    return e, objs


PROPS = {}

# paw coin
parts = [cyl(PURPLE, (0, 0, 0), 1.0, 0.3, rot=(90, 0, 0), bevel=0.1), ball(YELLOW, (0, -0.15, -0.22), (0.42, 0.11, 0.35))]
for x, z, r in ((-0.53, 0.17, 0.17), (-0.2, 0.46, 0.19), (0.2, 0.46, 0.19), (0.53, 0.17, 0.17)):
    parts.append(ball(YELLOW, (x, -0.15, z), (r, 0.1, r * 1.2)))
PROPS["paw"] = group("paw", parts, rot=(10, -14, 12))

# bone
L, R = 1.5, 0.19
parts = [cyl(PINK, (0, 0, 0), R, L, rot=(0, 90, 0))]
for sx in (-1, 1):
    for sz in (-1, 1):
        parts.append(ball(PINK, (sx * L / 2, 0, sz * R * 0.95), R * 1.5))
PROPS["bone"] = group("bone", parts, rot=(0, -28, 0))

# ball with a stripe
PROPS["ball"] = group("ball", [ball(YELLOW, (0, 0, 0), 0.9), torus(PURPLE, (0, 0, 0), 0.86, 0.085, rot=(22, 14, 0))])

# food bowl
parts = [cyl(PURPLE, (0, 0, 0), 1.0, 0.6, r2=0.82, bevel=0.09), ball(ORANGE, (0, 0, 0.27), (0.7, 0.7, 0.16))]
for i in range(8):
    a = i * 2 * pi / 8
    parts.append(ball(YELLOW, (0.36 * cos(a), 0.36 * sin(a), 0.42), 0.13))
parts.append(ball(YELLOW, (0, 0, 0.5), 0.14))
PROPS["bowl"] = group("bowl", parts)

# ---- festive props for the TwoPaws Claus page ----
RED = clay("#E5484D")


def box(mat, loc, size, rot=(0, 0, 0), bevel=0.06):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=[radians(a) for a in rot])
    o = bpy.context.object
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(mat)
    if bevel:
        mod = o.modifiers.new("bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 6
    return o


# envelope: white letter, purple flap, yellow paw seal
parts = [box(WHITE, (0, 0, 0), (2.0, 0.16, 1.35))]
bpy.ops.mesh.primitive_cylinder_add(vertices=3, radius=0.78, depth=0.1, location=(0, -0.09, 0.285),
                                    rotation=(radians(90), radians(180), 0))
flap = bpy.context.object            # a triangle pointing down from the top edge
flap.scale = (1.42, 1.0, 1.0)
flap.data.materials.append(PURPLE)
parts.append(flap)
parts += [ball(YELLOW, (0, -0.17, -0.2), (0.2, 0.07, 0.17))]
for x, z, r in ((-0.24, 0.0, 0.075), (-0.08, 0.12, 0.085), (0.08, 0.12, 0.085), (0.24, 0.0, 0.075)):
    parts.append(ball(YELLOW, (x, -0.17, z), (r, 0.06, r * 1.2)))
PROPS["letter"] = group("letter", parts, rot=(8, -10, -8))

# gift: purple box, yellow ribbon and bow
parts = [box(PURPLE, (0, 0, 0), (1.5, 1.5, 1.3)),
         box(YELLOW, (0, 0, 0), (0.32, 1.54, 1.34), bevel=0.03),
         box(YELLOW, (0, 0, 0), (1.54, 0.32, 1.34), bevel=0.03),
         torus(YELLOW, (-0.3, 0, 0.82), 0.24, 0.09, rot=(90, 0, 25)),
         torus(YELLOW, (0.3, 0, 0.82), 0.24, 0.09, rot=(90, 0, -25)),
         ball(YELLOW, (0, 0, 0.74), 0.14)]
PROPS["gift"] = group("gift", parts, rot=(0, 0, 28))

# heart: for the pets a letter helps.
# One piece of puffed clay: take a heart outline, solve a soap-bubble (Poisson) height over it so the
# lobes, the notch and the tip all swell smoothly, then mirror it front and back.
def puffy_heart(mat, width=2.0, thickness=0.9, rays=360, rings=90):
    import numpy as np
    import bmesh

    # outline: the classic heart curve, smoothed so the tip and notch are soft like pressed clay
    t = np.linspace(0, 2 * pi, rays, endpoint=False)
    ox = 16 * np.sin(t) ** 3
    oy = 13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t)
    for _ in range(12):
        ox = (np.roll(ox, 1) + ox * 2 + np.roll(ox, -1)) / 4
        oy = (np.roll(oy, 1) + oy * 2 + np.roll(oy, -1)) / 4
    ox -= (ox.max() + ox.min()) / 2
    oy -= (oy.max() + oy.min()) / 2
    k = width / (ox.max() - ox.min())
    ox, oy = ox * k, oy * k

    # height field on a grid: laplacian(h) = -1 inside, h = 0 outside
    n = 360
    pad = 0.04
    xs = np.linspace(ox.min() - pad, ox.max() + pad, n)
    ys = np.linspace(oy.min() - pad, oy.max() + pad, n)
    gx, gy = np.meshgrid(xs, ys)
    inside = np.zeros_like(gx, dtype=bool)
    x0, y0, x1, y1 = ox, oy, np.roll(ox, -1), np.roll(oy, -1)
    for a, b, c, d in zip(x0, y0, x1, y1):           # even-odd point in polygon
        crosses = ((b > gy) != (d > gy)) & (gx < (c - a) * (gy - b) / (d - b + 1e-12) + a)
        inside ^= crosses
    hstep = xs[1] - xs[0]
    h = np.zeros_like(gx)
    for _ in range(6000):
        h[1:-1, 1:-1] = (h[:-2, 1:-1] + h[2:, 1:-1] + h[1:-1, :-2] + h[1:-1, 2:] + hstep * hstep) / 4
        h[~inside] = 0
    h /= h.max()

    def sample(px, py):
        fx = (px - xs[0]) / hstep
        fy = (py - ys[0]) / hstep
        i, j = int(fx), int(fy)
        u, v = fx - i, fy - j
        return (h[j, i] * (1 - u) * (1 - v) + h[j, i + 1] * u * (1 - v)
                + h[j + 1, i] * (1 - u) * v + h[j + 1, i + 1] * u * v)

    # mesh: rings from a centre point out to the outline, front (-Y) and back (+Y)
    cx, cy = 0.0, 0.05 * width
    bm = bmesh.new()

    # the grid is coarse right at the rim, so near the edge let the height fall off linearly along each
    # ray from a reading taken a little inside: sqrt of that gives a rim that rolls round with no seam
    RIM = 0.82

    def depth(px0, py0, s):
        if s >= 1:
            return 0.0
        if s <= RIM:
            hv = sample(cx + s * (px0 - cx), cy + s * (py0 - cy))
        else:
            hv = sample(cx + RIM * (px0 - cx), cy + RIM * (py0 - cy)) * (1 - s) / (1 - RIM)
        return thickness / 2 * sqrt(max(hv, 0.0))

    front_c = bm.verts.new((cx, -depth(cx, cy, 0), cy))
    back_c = bm.verts.new((cx, depth(cx, cy, 0), cy))
    front, back = [], []
    for r in range(1, rings + 1):
        s = (r / rings) ** 0.7                          # denser rings near the rim, where it curves most
        fr, br = [], []
        for px0, py0 in zip(ox, oy):
            px, py = cx + s * (px0 - cx), cy + s * (py0 - cy)
            d = depth(px0, py0, s)
            fv = bm.verts.new((px, -d, py))
            fr.append(fv)
            br.append(fv if r == rings else bm.verts.new((px, d, py)))
        front.append(fr)
        back.append(br)
    for c, layers, flip in ((front_c, front, False), (back_c, back, True)):
        for i in range(rays):
            j = (i + 1) % rays
            f = (c, layers[0][i], layers[0][j])
            bm.faces.new(f[::-1] if flip else f)
            for r in range(rings - 1):
                q = (layers[r][i], layers[r + 1][i], layers[r + 1][j], layers[r][j])
                if len(set(q)) == 4:
                    bm.faces.new(q[::-1] if flip else q)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("heart")
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new("heart", me)
    scene.collection.objects.link(o)
    o.modifiers.new("smooth", "SUBSURF").render_levels = 1
    return finish(o, mat)


PROPS["heart"] = group("heart", [puffy_heart(PINK)], rot=(4, -14, 6))

# camera and soft studio light
target = bpy.data.objects.new("target", None)
scene.collection.objects.link(target)


def aim(o):
    c = o.constraints.new("TRACK_TO")
    c.target = target
    c.track_axis = "TRACK_NEGATIVE_Z"
    c.up_axis = "UP_Y"


cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
cam.data.lens = 85
cam.location = (0, -9.5, 2.6)
scene.collection.objects.link(cam)
aim(cam)
scene.camera = cam

for name, loc, size, power in (("key", (-4, -5, 6), 6, 700), ("fill", (5, -4, 2), 5, 200), ("rim", (1, 5, 4), 4, 350)):
    ld = bpy.data.lights.new(name, "AREA")
    ld.size = size
    ld.energy = power
    lo = bpy.data.objects.new(name, ld)
    lo.location = loc
    scene.collection.objects.link(lo)
    aim(lo)

world = bpy.data.worlds.new("world")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (1, 0.96, 0.98, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.35
scene.world = world

scene.render.engine = "CYCLES"
scene.cycles.samples = SAMPLES
scene.cycles.use_denoising = True
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for backend in ("METAL", "OPTIX", "CUDA", "HIP", "ONEAPI"):
        try:
            prefs.compute_device_type = backend
        except TypeError:
            continue
        prefs.get_devices()
        if any(d.type == backend for d in prefs.devices):
            break
    for d in prefs.devices:
        d.use = True
    scene.cycles.device = "GPU"
except Exception as e:
    print("GPU unavailable:", e)
scene.render.film_transparent = True
scene.render.resolution_x = scene.render.resolution_y = SIZE
scene.view_settings.view_transform = "Standard"
scene.render.image_settings.file_format = "WEBP"
scene.render.image_settings.color_mode = "RGBA"
scene.render.image_settings.quality = 88

ONLY = set(argv[3].split(",")) if len(argv) > 3 else None  # e.g. "letter,gift,heart"

for name in PROPS:
    if ONLY and name not in ONLY:
        continue
    for other, (_, objs) in PROPS.items():
        for o in objs:
            o.hide_render = other != name
    scene.render.filepath = os.path.join(OUT_DIR, f"prop-{name}.webp")
    bpy.ops.render.render(write_still=True)
    print("RENDERED", scene.render.filepath)
