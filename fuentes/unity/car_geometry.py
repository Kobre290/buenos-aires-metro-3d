"""Small mesh helpers for build_train_car.py. Units are meters, Z is up."""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon

X, Y, Z = 0, 1, 2


class Piece:
    """Collects closed solids into one mesh with one material slot per name."""

    def __init__(self, name, detail=True):
        self.name = name
        self.detail = detail
        self.mesh = bpy.data.meshes.new(name)
        self.bm = bmesh.new()
        self.bm.loops.layers.uv.new("UVMap")
        self.materials = []
        self.random = random.Random(name)

    def box(self, low, high, material, bevel=0.004, grain=None):
        low, high = Vector(map(min, low, high)), Vector(map(max, low, high))
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        size = high - low
        bmesh.ops.scale(bm, vec=size, verts=bm.verts)
        bmesh.ops.translate(bm, vec=(low + high) / 2, verts=bm.verts)
        self._bevel(bm, min(bevel, min(size) * 0.4))
        self._add(bm, material, grain)

    def prism(self, outline, start, end, axis, material, holes=(), bevel=0.0, grain=None):
        """Extrudes a 2D outline, with optional holes, along an axis.

        The outline uses the two other axes in order: X gives (y, z), Y gives (x, z), Z gives (x, y).
        """
        loops = [list(outline), *map(list, holes)]
        points = [p for loop in loops for p in loop]
        triangles = tessellate_polygon([[Vector((a, b, 0)) for a, b in loop] for loop in loops])
        bm = bmesh.new()
        sides = [[bm.verts.new(_place(p, at, axis)) for p in points] for at in (start, end)]
        for verts in sides:
            for triangle in triangles:
                bm.faces.new([verts[i] for i in triangle])
        first = 0
        for loop in loops:
            count = len(loop)
            for i in range(count):
                a, b = first + i, first + (i + 1) % count
                bm.faces.new((sides[0][a], sides[0][b], sides[1][b], sides[1][a]))
            first += count
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        flat = [e for e in bm.edges if e.calc_face_angle(0) < 0.01]
        bmesh.ops.dissolve_edges(bm, edges=flat, use_verts=False) if not holes else None
        self._bevel(bm, bevel)
        self._add(bm, material, grain)

    def revolve(self, profile, center, material, segments=20, flutes=0, flute_depth=0.0, axis=Z,
                cap_start=True, cap_end=True, closed_profile=False):
        """Spins (radius, offset) points around X, Y or Z. Open ends are capped unless disabled."""
        segments = segments if self.detail else max(8, segments // 2)
        bm = bmesh.new()
        rings = []
        for radius, offset in profile:
            ring = []
            for i in range(segments):
                angle = 2 * math.pi * i / segments
                r = radius * (1 + flute_depth * math.cos(flutes * angle))
                c, s = r * math.cos(angle), r * math.sin(angle)
                if axis == Z:
                    pos = (center[0] + c, center[1] + s, center[2] + offset)
                elif axis == X:
                    pos = (center[0] + offset, center[1] + c, center[2] + s)
                else:
                    pos = (center[0] + c, center[1] + offset, center[2] + s)
                ring.append(bm.verts.new(pos))
            rings.append(ring)
        pairs = list(zip(rings, rings[1:])) + ([(rings[-1], rings[0])] if closed_profile else [])
        for low, high in pairs:
            for i in range(segments):
                j = (i + 1) % segments
                bm.faces.new((low[i], low[j], high[j], high[i]))
        if not closed_profile:
            if cap_start:
                bm.faces.new(rings[0])
            if cap_end:
                bm.faces.new(rings[-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        self._add(bm, material, axis)

    def tube(self, path, radius, material, segments=8, closed=False):
        """Sweeps a circle along a list of points."""
        path = [Vector(p) for p in path]
        bm = bmesh.new()
        rings = []
        count = len(path)
        normal = None
        for i, point in enumerate(path):
            before = path[i - 1] if i or closed else point
            after = path[(i + 1) % count] if i < count - 1 or closed else point
            tangent = (after - before).normalized()
            if normal is None:
                normal = tangent.orthogonal().normalized()
            normal = (normal - tangent * normal.dot(tangent)).normalized()
            side = tangent.cross(normal)
            rings.append([
                bm.verts.new(point + radius * (math.cos(a) * normal + math.sin(a) * side))
                for a in (2 * math.pi * k / segments for k in range(segments))])
        pairs = list(zip(rings, rings[1:])) + ([(rings[-1], rings[0])] if closed else [])
        for low, high in pairs:
            for i in range(segments):
                j = (i + 1) % segments
                bm.faces.new((low[i], low[j], high[j], high[i]))
        if not closed:
            bm.faces.new(rings[0])
            bm.faces.new(rings[-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        self._add(bm, material, None)

    def finish(self, mirror_x=False):
        """Returns the object. mirror_x adds a copy on the other side of the car."""
        if mirror_x:
            copy = self.bm.copy()
            bmesh.ops.transform(copy, matrix=Matrix.Scale(-1, 4, (1, 0, 0)), verts=copy.verts)
            bmesh.ops.reverse_faces(copy, faces=copy.faces)
            mesh = bpy.data.meshes.new("mirror")
            copy.to_mesh(mesh)
            copy.free()
            self.bm.from_mesh(mesh)
            bpy.data.meshes.remove(mesh)
        for face in self.bm.faces:
            face.smooth = True
        self.bm.to_mesh(self.mesh)
        self.bm.free()
        for name in self.materials:
            self.mesh.materials.append(bpy.data.materials.get(name) or bpy.data.materials.new(name))
        self.mesh.set_sharp_from_angle(angle=math.radians(35))
        obj = bpy.data.objects.new(self.name, self.mesh)
        bpy.context.scene.collection.objects.link(obj)
        if self.detail:
            weighted = obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
            weighted.keep_sharp = True
        return obj

    def _bevel(self, bm, width):
        if self.detail and width > 0.0005:
            edges = [e for e in bm.edges if e.calc_face_angle(0) > 0.5]
            bmesh.ops.bevel(bm, geom=edges, offset=width, segments=1, profile=0.5, affect="EDGES", clamp_overlap=True)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.00005)
            bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=0.00005)

    def _add(self, bm, material, grain):
        if material not in self.materials:
            self.materials.append(material)
        index = self.materials.index(material)
        uv = bm.loops.layers.uv.new("UVMap")
        if grain is None:
            spans = [max(v.co[a] for v in bm.verts) - min(v.co[a] for v in bm.verts) for a in range(3)]
            grain = spans.index(max(spans))
        # Every plank starts at its own place of the texture, so that they do not repeat.
        shift = Vector((self.random.random(), self.random.random()))
        for face in bm.faces:
            face.material_index = index
            facing = max(range(3), key=lambda a: abs(face.normal[a]))
            plane = [a for a in range(3) if a != facing]
            along = grain if grain in plane else plane[0]
            across = plane[1] if along == plane[0] else plane[0]
            for loop in face.loops:
                loop[uv].uv = Vector((loop.vert.co[along], loop.vert.co[across])) + shift
        mesh = bpy.data.meshes.new("part")
        bm.to_mesh(mesh)
        bm.free()
        self.bm.from_mesh(mesh)
        bpy.data.meshes.remove(mesh)


def _place(point, at, axis):
    a, b = point
    return {X: (at, a, b), Y: (a, at, b), Z: (a, b, at)}[axis]


def rectangle(a0, a1, b0, b1):
    return [(a0, b0), (a1, b0), (a1, b1), (a0, b1)]


def arched(a0, a1, b0, b1, rise, steps=8):
    """A rectangle whose top side is a low arch. b1 is the highest point."""
    half, middle = (a1 - a0) / 2, (a0 + a1) / 2
    top = [(middle + half * math.cos(t), b1 - rise + rise * math.sin(t))
           for t in (math.pi * i / steps for i in range(steps + 1))]
    return [(a0, b0), (a1, b0), *top]


def circle(a, b, radius, steps=24):
    """2D circular loop around (a, b)."""
    return [(a + radius * math.cos(2 * math.pi * i / steps), b + radius * math.sin(2 * math.pi * i / steps))
            for i in range(steps)]


def rounded(a0, a1, b0, b1, radius, steps=4):
    points = []
    for a, b, start in ((a1 - radius, b0 + radius, -90), (a1 - radius, b1 - radius, 0),
                        (a0 + radius, b1 - radius, 90), (a0 + radius, b0 + radius, 180)):
        for i in range(steps + 1):
            t = math.radians(start + 90 * i / steps)
            points.append((a + radius * math.cos(t), b + radius * math.sin(t)))
    return points
