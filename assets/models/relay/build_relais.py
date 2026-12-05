"""Construit le modele du relais (antenne sci-fi rouillee) et l'exporte en .glb.

Usage (depuis la racine du projet) :
    blender -b --factory-startup --python assets/models/relay/build_relais.py

Produit, a cote de ce script :
    relais_antenne.glb    le modele importe par scenes/main.tscn

Gabarit (en metres, axe vertical = Z dans Blender, Y dans Godot) :
    socle r 3.1 -> 2.6 sur 1.2 m, tout reste dans la collision du relais (r 3, h 9).
    Le berceau du sommet est vide : le coeur lumineux (Core, y = 8.6, r 1.25)
    reste un noeud Godot, anime par scripts/relay.gd.
"""
import bpy, bmesh, math, os
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def mat(name, base, metal=0.0, rough=0.6, emis=None, strength=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*base, 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    if emis:
        b.inputs["Emission Color"].default_value = (*emis, 1)
        b.inputs["Emission Strength"].default_value = strength
    return m


M = {
    "rouille": mat("Relais_Rouille", (0.2, 0.09, 0.045), 0.55, 0.85),
    "acier": mat("Relais_Acier", (0.16, 0.17, 0.19), 0.85, 0.42),
    "beton": mat("Relais_Beton", (0.36, 0.31, 0.25), 0.0, 0.95),
    "peinture": mat("Relais_Peinture", (0.33, 0.31, 0.2), 0.2, 0.75),
    "cable": mat("Relais_Cable", (0.025, 0.025, 0.025), 0.0, 0.55),
    "cyan": mat("Relais_Lumiere_Cyan", (0.35, 0.8, 1.0), 0.0, 0.4, (0.35, 0.8, 1.0), 3.0),
    "rouge": mat("Relais_Lumiere_Rouge", (1.0, 0.15, 0.1), 0.0, 0.4, (1.0, 0.15, 0.08), 4.0),
}
BM = {k: bmesh.new() for k in M}


def beam(key, a, b, t=0.1, t2=None, round_=False, seg=8):
    a, b = Vector(a), Vector(b)
    d = b - a
    rot = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4()
    m = Matrix.Translation((a + b) / 2) @ rot
    if round_:
        bmesh.ops.create_cone(BM[key], cap_ends=True, segments=seg, radius1=t / 2,
                              radius2=(t2 or t) / 2, depth=d.length, matrix=m)
    else:
        bmesh.ops.create_cube(BM[key], size=1.0, matrix=m @ Matrix.Diagonal((t, t2 or t, d.length, 1)))


def box(key, c, s, rz=0.0):
    bmesh.ops.create_cube(BM[key], size=1.0, matrix=Matrix.Translation(c) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Diagonal((*s, 1)))


def cyl(key, c, r1, r2, h, seg=32, rot=Matrix()):
    bmesh.ops.create_cone(BM[key], cap_ends=True, segments=seg, radius1=r1, radius2=r2, depth=h,
                          matrix=Matrix.Translation(c) @ rot)


def sphere(key, c, r):
    bmesh.ops.create_uvsphere(BM[key], u_segments=12, v_segments=8, radius=r, matrix=Matrix.Translation(c))


def polar(r, a, z):
    return Vector((r * math.cos(a), r * math.sin(a), z))


OCT = Matrix.Rotation(math.pi / 8, 4, 'Z')

# --- Socle beton octogonal + contreforts
cyl("beton", (0, 0, 0.6), 3.1, 2.6, 1.2, seg=8, rot=OCT)
cyl("acier", (0, 0, 1.25), 2.2, 2.2, 0.1, seg=8, rot=OCT)
for k in range(4):
    a = math.pi / 4 + k * math.pi / 2
    beam("rouille", polar(2.7, a, 0.9), polar(1.45, a, 2.6), 0.14)

# --- Mat en treillis
levels = [1.3, 2.75, 4.2, 5.7, 7.15]


def rad(z):
    return 1.6 + (0.9 - 1.6) * (z - 1.3) / (7.15 - 1.3)


corners = [math.pi / 4 + k * math.pi / 2 for k in range(4)]
for a in corners:
    beam("rouille", polar(rad(1.3), a, 1.3), polar(rad(7.15), a, 7.15), 0.17)
for i, z in enumerate(levels):
    for k in range(4):
        beam("rouille", polar(rad(z), corners[k], z), polar(rad(z), corners[(k + 1) % 4], z), 0.1)
    if i < len(levels) - 1:
        z2 = levels[i + 1]
        for k in range(4):
            a1, a2 = corners[k], corners[(k + 1) % 4]
            beam("rouille", polar(rad(z), a1, z), polar(rad(z2), a2, z2), 0.065)
            beam("rouille", polar(rad(z), a2, z), polar(rad(z2), a1, z2), 0.065)

# --- Plateforme intermediaire + garde-corps
cyl("acier", (0, 0, 4.2), 2.1, 2.1, 0.08, seg=8, rot=OCT)
posts = [polar(2.0, math.pi / 8 + k * math.pi / 4, 0) for k in range(8)]
for p in posts:
    beam("acier", (p.x, p.y, 4.24), (p.x, p.y, 5.1), 0.06, round_=True)
for k in range(8):
    p, q = posts[k], posts[(k + 1) % 8]
    beam("acier", (p.x, p.y, 5.1), (q.x, q.y, 5.1), 0.05, round_=True)
    beam("acier", (p.x, p.y, 4.68), (q.x, q.y, 4.68), 0.04, round_=True)

# --- Berceau du coeur (coeur Godot a 8.6 m, rayon ~1.3 en pulsant)
cyl("acier", (0, 0, 7.18), 1.25, 1.25, 0.1, seg=24)
N = 20
for k in range(N):
    beam("acier", polar(1.75, 2 * math.pi * k / N, 7.2), polar(1.75, 2 * math.pi * (k + 1) / N, 7.2), 0.14)
for a in corners:
    beam("acier", polar(rad(7.15), a, 7.15), polar(1.75, a, 7.2), 0.12)
R = 1.8
for ca in [k * math.pi / 2 for k in range(4)]:
    pts = []
    for j in range(9):
        t = math.radians(-48 + j * (108 / 8))
        pts.append(polar(R * math.cos(t), ca, 8.6 + R * math.sin(t)))
    for j in range(8):
        beam("rouille", pts[j], pts[j + 1], 0.16 - j * 0.01)
    sphere("cyan", pts[-1], 0.07)
    box("cyan", polar(1.9, ca, 8.6), (0.05, 0.18, 0.35), rz=ca)

# --- Antennes avec balises
for i, a in enumerate([math.radians(45), math.radians(165), math.radians(285)]):
    base = polar(1.75, a, 7.2)
    h = [12.2, 11.0, 11.6][i]
    top = polar(1.55, a, h)
    beam("acier", base, top, 0.07, 0.035, round_=True)
    for z in (9.4, 10.3):
        p = base.lerp(top, (z - 7.2) / (h - 7.2))
        d = polar(1, a + math.pi / 2, 0)
        beam("acier", p - d * 0.35, p + d * 0.35, 0.03, round_=True)
    sphere("rouge", top + Vector((0, 0, 0.06)), 0.08)

# --- Parabole
aim = Vector((0.85, 0, 0.5)).normalized()
rot = Vector((0, 0, 1)).rotation_difference(aim).to_matrix().to_4x4()
dc = polar(1.75, 0, 6.3)
cyl("peinture", dc, 0.85, 0.12, 0.3, seg=32, rot=rot)
beam("acier", dc, dc + aim * 0.9, 0.04, round_=True)
beam("acier", polar(rad(5.7), 0, 5.7), dc, 0.1)

# --- Armoires techniques + cables
for a in (0.0, math.pi):
    c = polar(2.05, a, 1.75)
    box("peinture", c, (0.55, 0.85, 0.9), rz=a)
    box("cyan", c + polar(0.28, a, 0.25), (0.02, 0.4, 0.06), rz=a)
    p0 = c + Vector((0, 0, 0.45))
    p1 = polar(rad(4.0) * 0.6, a, 4.0)
    prev = p0
    for j in range(1, 9):
        t = j / 8
        p = p0.lerp(p1, t)
        p.z -= math.sin(t * math.pi) * 0.35
        beam("cable", prev, p, 0.06, round_=True, seg=6)
        prev = p
box("peinture", polar(1.5, math.pi / 2, 4.6), (0.7, 0.4, 0.7), rz=math.pi / 2)

# --- Petites lumieres sur les montants
for a in corners:
    for z in (2.75, 5.7):
        box("cyan", polar(rad(z) + 0.1, a, z + 0.25), (0.04, 0.1, 0.22), rz=a)

# --- Objets (un par materiau)
tris = 0
for k, bm in BM.items():
    me = bpy.data.meshes.new("Relais_" + k)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new("Relais_" + k, me)
    o.data.materials.append(M[k])
    sc.collection.objects.link(o)
    tris += sum(len(p.vertices) - 2 for p in me.polygons)

bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, "relais_antenne.glb"), export_format='GLB',
                          export_apply=True, export_yup=True)
# Pas de .blend dans le projet : Godot tenterait de l'importer (il lui faut
# alors le chemin de Blender). Ce script est la source du modele.
print(f"RELAIS_OK triangles={tris}")
