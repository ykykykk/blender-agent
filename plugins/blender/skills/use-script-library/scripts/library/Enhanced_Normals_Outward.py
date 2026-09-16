import bpy
import bmesh
import math
import sys
from collections import deque
from mathutils import Vector
from mathutils.bvhtree import BVHTree


OBSERVER_COUNT = 128
VIEW_GRID = 16
HEMISPHERE_RAYS = 32
FIRST_HIT_WEIGHT = 4.0
CONSISTENCY_WEIGHT = 0.35


def _fibonacci_directions(count):
    golden_angle = math.pi * (3 - math.sqrt(5))
    for index in range(count):
        z = 1 - 2 * (index + 0.5) / count
        ring = math.sqrt(max(0, 1 - z * z))
        angle = index * golden_angle
        yield Vector((math.cos(angle) * ring, math.sin(angle) * ring, z))


def _bounds(bm):
    minimum = Vector(tuple(min(vert.co[axis] for vert in bm.verts) for axis in range(3)))
    maximum = Vector(tuple(max(vert.co[axis] for vert in bm.verts) for axis in range(3)))
    center = (minimum + maximum) * 0.5
    radius = max((vert.co - center).length for vert in bm.verts)
    if radius == 0:
        raise RuntimeError("The active mesh has no usable volume")
    return center, radius


def _visibility_scores(bm):
    tree = BVHTree.FromBMesh(bm)
    center, radius = _bounds(bm)
    directions = list(_fibonacci_directions(OBSERVER_COUNT))
    keep = [0.0] * len(bm.faces)
    flip = [0.0] * len(bm.faces)
    observer_radius = radius * 2.5

    for outward in directions:
        helper = Vector((0, 0, 1)) if abs(outward.z) < 0.9 else Vector((0, 1, 0))
        axis_u = outward.cross(helper).normalized()
        axis_v = outward.cross(axis_u).normalized()
        for row in range(VIEW_GRID):
            y = (2 * (row + 0.5) / VIEW_GRID - 1) * radius
            for column in range(VIEW_GRID):
                x = (2 * (column + 0.5) / VIEW_GRID - 1) * radius
                if x * x + y * y > radius * radius:
                    continue
                origin = center + outward * observer_radius + axis_u * x + axis_v * y
                hit = tree.ray_cast(origin, -outward, observer_radius + radius * 1.1)
                if hit[0] is None:
                    continue
                face = bm.faces[hit[2]]
                alignment = face.normal.dot(outward)
                weight = FIRST_HIT_WEIGHT * abs(alignment)
                if alignment >= 0:
                    keep[face.index] += weight
                else:
                    flip[face.index] += weight

    escape_directions = list(_fibonacci_directions(HEMISPHERE_RAYS))
    epsilon = radius * 1e-5
    for face in bm.faces:
        origin = face.calc_center_median()
        for direction in escape_directions:
            alignment = face.normal.dot(direction)
            if abs(alignment) < 0.1:
                continue
            hit = tree.ray_cast(origin + direction * epsilon, direction, radius * 5)
            if hit[0] is None:
                weight = face.calc_area() * abs(alignment)
                if alignment > 0:
                    keep[face.index] += weight
                else:
                    flip[face.index] += weight
    return keep, flip


def _edge_direction(face, edge):
    for loop in face.loops:
        if loop.edge == edge:
            return 1 if loop.vert == edge.verts[0] else -1
    raise RuntimeError("Invalid patch edge")


def _face_constraints(bm):
    raw = {}
    for edge in bm.edges:
        linked = list(edge.link_faces)
        for left_index in range(len(linked)):
            for right_index in range(left_index + 1, len(linked)):
                left = linked[left_index].index
                right = linked[right_index].index
                if left > right:
                    left, right = right, left
                parity = int(_edge_direction(linked[left_index], edge) == _edge_direction(linked[right_index], edge))
                weights = raw.setdefault((left, right), [0.0, 0.0])
                weights[parity] += edge.calc_length()
    result = []
    for (left, right), (same, opposite) in raw.items():
        parity = int(opposite > same)
        weight = abs(opposite - same)
        if weight:
            result.append((left, right, parity, weight))
    return result


class _Flow:
    def __init__(self, size):
        self.graph = [[] for _ in range(size)]

    def add(self, source, target, capacity):
        forward = [target, float(capacity), len(self.graph[target])]
        reverse = [source, 0.0, len(self.graph[source])]
        self.graph[source].append(forward)
        self.graph[target].append(reverse)

    def cut(self, source, sink):
        size = len(self.graph)
        while True:
            level = [-1] * size
            level[source] = 0
            queue = deque([source])
            while queue:
                node = queue.popleft()
                for target, capacity, _ in self.graph[node]:
                    if capacity > 1e-12 and level[target] < 0:
                        level[target] = level[node] + 1
                        queue.append(target)
            if level[sink] < 0:
                break
            cursor = [0] * size

            def send(node, amount):
                if node == sink:
                    return amount
                while cursor[node] < len(self.graph[node]):
                    edge = self.graph[node][cursor[node]]
                    target, capacity, reverse = edge
                    if capacity > 1e-12 and level[target] == level[node] + 1:
                        pushed = send(target, min(amount, capacity))
                        if pushed > 1e-12:
                            edge[1] -= pushed
                            self.graph[target][reverse][1] += pushed
                            return pushed
                    cursor[node] += 1
                return 0.0

            while send(source, float("inf")) > 1e-12:
                pass

        reachable = {source}
        queue = deque([source])
        while queue:
            node = queue.popleft()
            for target, capacity, _ in self.graph[node]:
                if capacity > 1e-12 and target not in reachable:
                    reachable.add(target)
                    queue.append(target)
        return reachable


def _graph_cut(keep, flip, constraints):
    count = len(keep)
    adjacency = [[] for _ in range(count)]
    for left, right, parity, weight in constraints:
        adjacency[left].append((right, parity, weight))
        adjacency[right].append((left, parity, weight))

    gauge = [None] * count
    for start in range(count):
        if gauge[start] is not None:
            continue
        gauge[start] = 0
        stack = [start]
        while stack:
            node = stack.pop()
            for target, parity, _ in adjacency[node]:
                expected = gauge[node] ^ parity
                if gauge[target] is None:
                    gauge[target] = expected
                    stack.append(target)

    source, sink = count, count + 1
    flow = _Flow(count + 2)
    for node in range(count):
        cost_keep, cost_flip = flip[node], keep[node]
        if gauge[node]:
            cost_keep, cost_flip = cost_flip, cost_keep
        flow.add(source, node, cost_flip)
        flow.add(node, sink, cost_keep)

    mean_evidence = (sum(keep) + sum(flip)) / max(count, 1)
    mean_constraint = sum(weight for _, _, _, weight in constraints) / max(len(constraints), 1)
    for left, right, parity, weight in constraints:
        if gauge[left] ^ gauge[right] != parity:
            continue
        capacity = CONSISTENCY_WEIGHT * mean_evidence * weight / max(mean_constraint, 1e-12)
        flow.add(left, right, capacity)
        flow.add(right, left, capacity)

    old_limit = sys.getrecursionlimit()
    sys.setrecursionlimit(max(old_limit, count * 2 + 100))
    try:
        reachable = flow.cut(source, sink)
    finally:
        sys.setrecursionlimit(old_limit)
    return [int((node not in reachable) ^ gauge[node]) for node in range(count)]


def orient_normals_outward(obj):
    if not obj or obj.type != "MESH" or obj.mode != "OBJECT":
        raise RuntimeError("Select one mesh object in Object Mode")

    bm = bmesh.new()
    bm.from_mesh(obj.data)
    if not bm.faces:
        bm.free()
        raise RuntimeError("The active mesh has no faces")
    bm.faces.ensure_lookup_table()
    bm.faces.index_update()
    bm.normal_update()
    keep, flip = _visibility_scores(bm)
    constraints = _face_constraints(bm)
    decisions = _graph_cut(keep, flip, constraints)
    faces_to_flip = [face for face, decision in zip(bm.faces, decisions) if decision]
    if faces_to_flip:
        bmesh.ops.reverse_faces(bm, faces=faces_to_flip)

    face_count = len(bm.faces)
    unresolved = sum(keep[index] + flip[index] <= 1e-12 for index in range(face_count))
    bm.normal_update()
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    return face_count, len(faces_to_flip), unresolved


def main():
    faces, flipped, unresolved = orient_normals_outward(bpy.context.active_object)
    print(f"Oriented {faces} face(s); flipped {flipped}; unresolved {unresolved}")


if __name__ == "__main__":
    main()
