"""Заглушка между колодками Avid Juicy: строит avid_juicy_pad_spacer.blend и .stl рядом с собой.

Запуск из этой папки:
  Blender --background --factory-startup --python-expr "import runpy; runpy.run_path('build_pad_spacer.py', run_name='__main__')"

Миллиметры. Модель лежит в ориентации печати: дно на столе (z = 0). Тонкая
середина стоит посередине толщины концов и ножки, утолщения выступают с обеих
сторон поровну; блок растёт вверх от стола. Контур снят с фото фирменной заглушки; масштаб — тонкая
середина пластины между утолщениями равна ширине колодки Juicy, 32 мм.
"""
import bpy, bmesh, math, os, struct

# --- параметры, которые правятся после пробной печати ---
XY_SCALE = 1.0       # общий масштаб в плане (толщины не меняет)
T_THIN = 2.2         # тонкая середина пластины, встаёт между колодками; стоит посередине T_THICK
T_THICK = 3.5        # утолщения на концах пластины и ножка
BLOCK_H = 10.0       # высота блока на конце ножки
BLOCK_FLOOR = 4.0    # дно карманов блока
BLOCK_WALL = 1.2     # стенки и перегородка блока
BLOCK_WALL_STEM = 2.0  # стенка блока со стороны ножки
HOLE_D = 4.4         # отверстие в треугольнике
ENGRAVE = 0.4        # глубина гравировки стрелки и надписи
GROOVE = 0.5         # ширина линии контура стрелки
FONT = '/System/Library/Fonts/Supplemental/Arial Bold.ttf'  # нет файла — встроенный шрифт Blender

# --- геометрия, снятая с фото ---
# X — от зацепов к блоку, Y — от нижней площадки к треугольнику.
# Контур пластины с ножкой; замыкается прямой поперёк ножки внутри блока.
OUTLINE = [
    (48.85, 19.42), (48.63, 19.79), (48.42, 20.99), (48.18, 21.52), (48.03, 21.67), (47.85, 21.75),
    (46.81, 21.89), (45.39, 21.94), (42.44, 21.93), (41.23, 21.98), (40.35, 21.93), (31.62, 21.98),
    (30.47, 21.91), (29.41, 21.95), (28.36, 21.82), (27.63, 21.50), (27.29, 21.30), (27.04, 21.07),
    (26.54, 20.52), (26.38, 20.17), (26.12, 19.23), (26.02, 18.57), (26.06, 17.29), (26.01, 15.51),
    (26.05, 14.87), (26.00, 14.21), (26.03, 13.60), (25.94, 13.01), (25.22, 10.85), (24.87, 10.10),
    (24.72, 9.42), (24.39, 8.41), (23.61, 6.44), (23.35, 5.40), (22.77, 4.04), (22.23, 3.13),
    (21.94, 2.82), (21.53, 2.51), (20.54, 2.03), (19.04, 1.63), (17.93, 1.48), (16.37, 1.01),
    (15.04, 0.73), (14.22, 0.45), (12.81, 0.08), (12.09, -0.01), (11.44, 0.08), (10.97, 0.21),
    (10.58, 0.38), (10.04, 0.72), (9.68, 1.03), (9.17, 1.68), (8.96, 2.01), (8.78, 2.44),
    (8.13, 4.81), (7.81, 6.59), (7.60, 7.33), (7.06, 10.00), (6.99, 10.61), (6.41, 13.92),
    (6.11, 16.58), (6.06, 18.38), (5.99, 18.74), (5.86, 19.02), (5.59, 19.36), (5.24, 19.65),
    (4.89, 19.79), (4.24, 19.92), (3.84, 19.91), (3.49, 19.84), (2.85, 19.41), (2.52, 19.29),
    (2.01, 19.26), (1.62, 19.35), (0.63, 19.82), (0.26, 20.13), (0.06, 20.59), (0.02, 21.41),
    (0.05, 22.36), (0.25, 22.93), (0.55, 23.25), (1.78, 24.11), (2.05, 24.24), (2.54, 24.35),
    (5.11, 24.35), (6.36, 24.54), (6.75, 24.76), (7.30, 25.25), (7.81, 25.93), (8.04, 26.45),
    (8.14, 26.83), (8.15, 27.17), (8.08, 27.57), (7.94, 27.93), (7.60, 28.58), (7.39, 28.90),
    (7.14, 29.14), (6.63, 29.51), (6.23, 29.67), (5.57, 29.76), (3.44, 29.80), (2.34, 29.88),
    (1.31, 30.45), (0.65, 30.93), (0.28, 31.36), (0.11, 31.79), (0.04, 32.37), (0.06, 33.41),
    (0.17, 33.89), (0.38, 34.22), (0.82, 34.50), (1.69, 34.89), (2.15, 34.99), (2.51, 34.97),
    (2.79, 34.84), (3.59, 34.31), (3.88, 34.21), (4.15, 34.20), (4.74, 34.32), (5.25, 34.56),
    (5.62, 34.86), (5.92, 35.27), (6.10, 35.70), (6.18, 36.07), (6.17, 37.43), (6.54, 40.30),
    (6.80, 41.85), (7.04, 42.83), (7.21, 44.06), (7.41, 44.82), (7.94, 47.48), (8.40, 49.51),
    (8.70, 50.49), (8.86, 51.21), (9.26, 52.35), (9.76, 53.18), (10.05, 53.50), (10.50, 53.88),
    (10.89, 54.12), (11.24, 54.26), (12.14, 54.41), (12.96, 54.33), (13.90, 54.01), (14.63, 53.51),
    (15.59, 52.49), (17.01, 51.19), (18.83, 49.34), (19.50, 48.71), (20.70, 47.45), (21.32, 46.87),
    (22.90, 45.24), (24.04, 44.13), (24.96, 43.15), (25.20, 42.74), (25.46, 42.15), (25.83, 40.90),
    (25.90, 39.38), (25.89, 35.63), (25.96, 34.94), (26.09, 34.28), (26.35, 33.63), (26.70, 33.10),
    (27.16, 32.65), (27.73, 32.31), (28.50, 32.00), (29.28, 31.87), (31.69, 31.85), (33.20, 31.76),
    (39.04, 31.83), (40.48, 31.78), (43.81, 31.78), (45.41, 31.87), (46.32, 31.81), (47.79, 31.94),
    (48.18, 32.06), (48.33, 32.18), (48.43, 32.34), (48.50, 32.65), (48.63, 34.02), (48.86, 34.51),
]

# Границы утолщений: выше TOP_STEP и ниже BOT_STEP пластина толстая, между ними — тонкая.
TOP_STEP = [(-5.0, 42.22), (4.44, 42.22), (10.37, 40.15), (24.81, 39.85), (30.0, 41.81)]
BOT_STEP = [(-5.0, 4.07), (4.44, 4.07), (10.0, 8.0), (21.85, 8.37), (23.70, 7.63), (26.67, 5.56), (30.0, 3.00)]
# Ножка толщиной T_THICK: правее STEM_X между STEM_Y0 и STEM_Y1 (с запасом на скругления).
STEM_X, STEM_Y0, STEM_Y1 = 27.0, 21.0, 33.4
BLOCK = (48.5, 57.55, 18.74, 35.56)   # x0, x1, y0, y1
HOLE_C = (12.96, 45.37)
ARROW = [(16.44, 38.52), (11.85, 30.74), (14.22, 30.74), (14.22, 14.07),
         (18.52, 14.07), (18.52, 30.74), (20.74, 30.74)]
TEXT = 'ROTATION'
TEXT_C = (16.37, 22.40)   # центр надписи; читается снизу вверх вдоль стрелки
TEXT_LEN = 14.0
TEXT_CAP_MAX = 2.4

NAME = 'avid_juicy_pad_spacer'


def area2(poly):
    return sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]))


def prism(name, poly, z0, z1):
    if area2(poly) < 0:
        poly = poly[::-1]
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, z0)) for x, y in poly]
    f = bm.faces.new(vs)
    f.normal_flip()  # bottom faces down
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    top = [e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=top, vec=(0, 0, z1 - z0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return to_obj(name, bm)


def ring_prism(name, outer, inner, z0, z1):
    """Prism between two loops with equal vertex count (a groove)."""
    if area2(outer) < 0:
        outer, inner = outer[::-1], inner[::-1]
    bm = bmesh.new()
    n = len(outer)
    L = [[bm.verts.new((x, y, z)) for x, y in loop] for z in (z0, z1) for loop in (outer, inner)]
    ob, ib, ot, it = L
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((ob[i], ob[j], ot[j], ot[i]))
        bm.faces.new((ib[j], ib[i], it[i], it[j]))
        bm.faces.new((ot[i], ot[j], it[j], it[i]))
        bm.faces.new((ob[j], ob[i], ib[i], ib[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return to_obj(name, bm)


def box(name, x0, x1, y0, y1, z0, z1):
    return prism(name, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1)


def cylinder(name, c, d, z0, z1, seg=64):
    poly = [(c[0] + d / 2 * math.cos(2 * math.pi * i / seg), c[1] + d / 2 * math.sin(2 * math.pi * i / seg)) for i in range(seg)]
    return prism(name, poly, z0, z1)


def to_obj(name, bm):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def offset(poly, d):
    """Miter offset of a CCW polygon; d > 0 grows it."""
    if area2(poly) < 0:
        poly = poly[::-1]
    n = len(poly); out = []
    for i in range(n):
        p0, p1, p2 = poly[i - 1], poly[i], poly[(i + 1) % n]
        def nrm(a, b):
            dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy)
            return (dy / L, -dx / L)
        n0, n1 = nrm(p0, p1), nrm(p1, p2)
        bx, by = n0[0] + n1[0], n0[1] + n1[1]
        k = d / (1 + n0[0] * n1[0] + n0[1] * n1[1])
        out.append((p1[0] + bx * k, p1[1] + by * k))
    return out


def boolean(target, cutter, op):
    mod = target.modifiers.new('b', 'BOOLEAN')
    mod.operation = op; mod.solver = 'EXACT'; mod.object = cutter
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(target.evaluated_get(dg))
    old = target.data
    target.modifiers.clear(); target.data = me
    bpy.data.meshes.remove(old)
    bpy.data.objects.remove(cutter)


def text_cutter(z0, z1):
    cu = bpy.data.curves.new('txt', 'FONT')
    cu.body = TEXT; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    if os.path.exists(FONT):
        cu.font = bpy.data.fonts.load(FONT)
    ob = bpy.data.objects.new('txt', cu)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    w, h = ob.dimensions.x, ob.dimensions.y
    s = min(TEXT_LEN / w, TEXT_CAP_MAX / h)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    bpy.data.objects.remove(ob)
    bm = bmesh.new(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    # centre the glyph outlines, scale, turn 90° so it reads bottom to top
    xs = [v.co.x for v in bm.verts]; ys = [v.co.y for v in bm.verts]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    for v in bm.verts:
        x, y = (v.co.x - cx) * s, (v.co.y - cy) * s
        v.co = (TEXT_C[0] - y, TEXT_C[1] + x, z0)
    r = bmesh.ops.extrude_face_region(bm, geom=list(bm.faces))
    top = [e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=top, vec=(0, 0, z1 - z0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return to_obj('txt_cut', bm), (w * s, h * s)


def write_stl(path, ob):
    me = ob.data
    me.calc_loop_triangles()
    tris = me.loop_triangles
    with open(path, 'wb') as f:
        f.write(NAME.encode()[:80].ljust(80, b'\0'))
        f.write(struct.pack('<I', len(tris)))
        for t in tris:
            f.write(struct.pack('<3f', *t.normal))
            for i in t.vertices:
                f.write(struct.pack('<3f', *me.vertices[i].co))
            f.write(b'\0\0')
    return len(tris)


def build():
    sc = bpy.context.scene
    sc.unit_settings.system = 'METRIC'; sc.unit_settings.scale_length = 0.001
    sc.unit_settings.length_unit = 'MILLIMETERS'
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)

    part = prism(NAME, OUTLINE, 0.0, T_THICK)
    thin = BOT_STEP + [(30.0, STEM_Y0), (STEM_X, STEM_Y0), (STEM_X, STEM_Y1), (30.0, STEM_Y1)] + TOP_STEP[::-1]
    z_lo, z_hi = (T_THICK - T_THIN) / 2, (T_THICK + T_THIN) / 2  # одна средняя плоскость с концами
    boolean(part, prism('thin_cut_top', thin, z_hi, T_THICK + 1), 'DIFFERENCE')
    boolean(part, prism('thin_cut_bottom', thin, -1.0, z_lo), 'DIFFERENCE')
    x0, x1, y0, y1 = BLOCK
    boolean(part, box('block', x0, x1, y0, y1, 0.0, BLOCK_H), 'UNION')
    ym = (y0 + y1) / 2
    for i, (a, b) in enumerate(((y0 + BLOCK_WALL, ym - BLOCK_WALL / 2), (ym + BLOCK_WALL / 2, y1 - BLOCK_WALL))):
        boolean(part, box('pocket%d' % i, x0 + BLOCK_WALL_STEM, x1 - BLOCK_WALL, a, b, BLOCK_FLOOR, BLOCK_H + 1), 'DIFFERENCE')
    boolean(part, cylinder('hole', HOLE_C, HOLE_D, -1.0, T_THICK + 1), 'DIFFERENCE')
    z0 = z_hi - ENGRAVE
    boolean(part, ring_prism('arrow_cut', offset(ARROW, GROOVE / 2), offset(ARROW, -GROOVE / 2), z0, z_hi + 1), 'DIFFERENCE')
    txt, txt_size = text_cutter(z0, z_hi + 1)
    boolean(part, txt, 'DIFFERENCE')
    if XY_SCALE != 1.0:
        for v in part.data.vertices:
            v.co.x *= XY_SCALE; v.co.y *= XY_SCALE

    here = os.path.dirname(os.path.abspath(__file__))
    ntri = write_stl(os.path.join(here, NAME + '.stl'), part)
    bpy.context.preferences.filepaths.save_version = 0  # без .blend1 рядом
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(here, NAME + '.blend'), compress=True)
    return part, ntri, txt_size


if __name__ == '__main__':
    part, ntri, txt_size = build()
    print('built', part.name, ntri, 'triangles; text %.2f x %.2f mm' % txt_size)
