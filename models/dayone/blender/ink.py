"""Ink outlines as real geometry (SKILL.md "Toon + ink world"), Cycles-safe.

  edges(ob, r, angle)   four-sided tubes on boundary edges and convex creases sharper than `angle`, as a child object
                        of ob (follows ob when a door or prop moves); concave junctions (wall/floor) get none
  hull(ob, t)           inverted-hull outline for round meshes: a flipped Solidify shell whose ink material is
                        transparent where the shell faces the camera (Cycles has no backface culling at render time)
Ink is emission in the plum near-black of the cards, seen by the camera only (no shadows, no bounce light).
"""
import math

import bmesh
import bpy
import numpy as np

from .common import hexcol

INK = "#241726"
R_DEFAULT = 0.0042


def _camera_only(ob):
    ob.visible_diffuse = False
    ob.visible_glossy = False
    ob.visible_transmission = False
    ob.visible_volume_scatter = False
    ob.visible_shadow = False
    ob["kind"] = "ink"


def ink_mat():
    m = bpy.data.materials.get("ink")
    if m:
        return m
    m = bpy.data.materials.new("ink")
    m.use_nodes = True
    nt = m.node_tree; N = nt.nodes
    for n in list(N):
        N.remove(n)
    e = N.new('ShaderNodeEmission'); e.inputs['Color'].default_value = hexcol(INK); e.inputs['Strength'].default_value = 1.0
    o = N.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], o.inputs[0])
    return m


def hull_mat():
    m = bpy.data.materials.get("ink_hull")
    if m:
        return m
    m = bpy.data.materials.new("ink_hull")
    m.use_nodes = True
    nt = m.node_tree; N, L = nt.nodes, nt.links
    for n in list(N):
        N.remove(n)
    e = N.new('ShaderNodeEmission'); e.inputs['Color'].default_value = hexcol(INK)
    tr = N.new('ShaderNodeBsdfTransparent')
    g = N.new('ShaderNodeNewGeometry')
    lp = N.new('ShaderNodeLightPath')
    # draw ink only on camera rays hitting the shell's inner (flipped -> front-facing) side; transparent otherwise
    mx = N.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'
    L.new(g.outputs['Backfacing'], mx.inputs[0])
    inv = N.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
    L.new(lp.outputs['Is Camera Ray'], inv.inputs[1]); L.new(inv.outputs[0], mx.inputs[1])
    ms = N.new('ShaderNodeMixShader'); L.new(mx.outputs[0], ms.inputs[0]); L.new(e.outputs[0], ms.inputs[1]); L.new(tr.outputs[0], ms.inputs[2])
    o = N.new('ShaderNodeOutputMaterial'); L.new(ms.outputs[0], o.inputs[0])
    return m


def _feature_edges(me, angle):
    bm = bmesh.new(); bm.from_mesh(me)
    out = []
    lim = math.radians(angle)
    for e in bm.edges:
        lf = e.link_faces
        if len(lf) == 1:
            out.append((tuple(e.verts[0].co), tuple(e.verts[1].co)))
        elif len(lf) == 2:
            if e.calc_face_angle_signed(0.0) > lim:
                out.append((tuple(e.verts[0].co), tuple(e.verts[1].co)))
    bm.free()
    return np.array(out, np.float64).reshape(-1, 2, 3)


def edges(ob, r=R_DEFAULT, angle=30.0, extend=0.6, name=None):
    """ink tubes along ob's feature edges, as a child of ob in ob's local (mesh) space"""
    E = _feature_edges(ob.data, angle)
    if not len(E):
        return None
    sx = max(ob.scale) if max(ob.scale) > 0 else 1.0
    rr = r / sx
    a, bb = E[:, 0], E[:, 1]
    d = bb - a; ln = np.linalg.norm(d, axis=1, keepdims=True) + 1e-12; d = d / ln
    a = a - d * extend * rr; bb = bb + d * extend * rr
    up = np.where(np.abs(d[:, 2:3]) < 0.9, [[0, 0, 1]], [[1, 0, 0]])
    u = np.cross(d, up); u /= np.linalg.norm(u, axis=1, keepdims=True); v = np.cross(d, u)
    offs = [(+1, +1), (-1, +1), (-1, -1), (+1, -1)]
    V = []
    for end in (a, bb):
        for su, sv in offs:
            V.append(end + rr * (su * u + sv * v))
    V = np.stack(V, 1).reshape(-1, 3)
    n = len(E); base = (np.arange(n) * 8)[:, None]
    F = np.concatenate([np.concatenate([base + k, base + (k + 1) % 4, base + 4 + (k + 1) % 4, base + 4 + k], 1) for k in range(4)], 0)
    me = bpy.data.meshes.new((name or ob.name) + "_ink")
    me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(np.float32).ravel())
    me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.ravel().astype(np.int32))
    me.polygons.add(len(F))
    me.polygons.foreach_set("loop_start", (np.arange(len(F)) * 4).astype(np.int32))
    me.polygons.foreach_set("loop_total", np.full(len(F), 4, np.int32))
    me.update(calc_edges=True)
    me.materials.append(ink_mat())
    ink = bpy.data.objects.new(me.name, me)
    for c in ob.users_collection:
        c.objects.link(ink)
    ink.parent = ob
    ink.matrix_parent_inverse.identity()
    _camera_only(ink)
    if "room" in ob:
        ink["room"] = ob["room"]
    return ink


def hull(ob, t=0.008):
    """inverted hull on a round mesh (needs smooth normals to look clean)"""
    ob.data.materials.append(hull_mat())
    sm = ob.modifiers.new("ink_hull", 'SOLIDIFY')
    sm.thickness = t; sm.offset = 1.0; sm.use_flip_normals = True; sm.use_rim = False
    sm.material_offset = len(ob.data.materials) - 1
    sm.use_even_offset = True
    return sm
