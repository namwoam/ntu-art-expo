# -*- coding: utf-8 -*-
"""Execute the part definitions of build_print_parts.py without Blender.

This is a partial check. It stubs bpy/bmesh/mathutils and runs everything up to
the export loop, which proves the 14 part definitions execute, that every helper
is called with arguments it accepts, and that part ids and quantities are unique
and sane.

It does NOT prove the geometry is watertight, manifold, or dimensionally
correct. Only a real Blender run does that:

    blender --background --factory-startup --python scripts/robotic_audience/build_print_parts.py
"""
import sys, types, math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / 'scripts' / 'robotic_audience' / 'build_print_parts.py'


class Obj:
    _n = 0

    def __init__(self, kind, **kw):
        Obj._n += 1
        self.name = 'obj%d' % Obj._n
        self.kind = kind
        self.kw = kw
        self.data = types.SimpleNamespace(name='mesh')
        self.scale = (1, 1, 1)
        self.rotation_euler = types.SimpleNamespace(x=0.0, y=0.0, z=0.0)
        self.modifiers = _Mods()
        self.users_collection = []
        self.display_type = ''
        self.hide_render = False
        self._props = {}

    def select_set(self, v): pass
    def hide_set(self, v): pass
    def __setitem__(self, k, v): self._props[k] = v
    def __getitem__(self, k): return self._props[k]


class _Mods:
    def __init__(self): self.items = []
    def new(self, name, kind):
        m = types.SimpleNamespace(name=name, type=kind, operation=None, solver=None, object=None)
        self.items.append(m)
        return m


class Coll:
    def __init__(self, name):
        self.name = name
        self.objects = _Objs()
        self.children = _Link()
        self.hide_render = False


class _Objs:
    def __init__(self): self._l = []
    def link(self, o):
        self._l.append(o)
        o.users_collection.append(_Owner(self))
    def unlink(self, o):
        if o in self._l: self._l.remove(o)
    def __iter__(self): return iter(self._l)


class _Owner:
    def __init__(self, objs): self.objects = objs


class _Link:
    def link(self, c): pass


def build_stubs():
    bpy = types.ModuleType('bpy')
    created = []

    def cube_add(size=1, location=(0, 0, 0), **kw):
        o = Obj('cube', size=size, location=location)
        created.append(o)
        bpy.context.object = o
        return {'FINISHED'}

    def cyl_add(vertices=32, radius=1, depth=1, location=(0, 0, 0), **kw):
        if radius <= 0 or depth <= 0:
            raise ValueError('non-positive cylinder radius=%r depth=%r' % (radius, depth))
        o = Obj('cyl', radius=radius, depth=depth, location=location)
        created.append(o)
        bpy.context.object = o
        return {'FINISHED'}

    bpy.ops = types.SimpleNamespace(
        mesh=types.SimpleNamespace(primitive_cube_add=cube_add, primitive_cylinder_add=cyl_add),
        object=types.SimpleNamespace(transform_apply=lambda **kw: None),
        wm=types.SimpleNamespace(save_as_mainfile=lambda **kw: None))

    scene = types.SimpleNamespace(
        collection=types.SimpleNamespace(children=_Link()),
        unit_settings=types.SimpleNamespace(system='', scale_length=1.0, length_unit=''),
        use_fake_user=False)
    scene_props = {}
    bpy.data = types.SimpleNamespace(
        scenes=types.SimpleNamespace(new=lambda n: _Scene(n)),
        collections=types.SimpleNamespace(new=lambda n: Coll(n)),
        meshes=types.SimpleNamespace(new_from_object=lambda o: None, remove=lambda m: None),
        objects=types.SimpleNamespace(new=lambda n, m: Obj('new')))
    bpy.context = types.SimpleNamespace(
        window=types.SimpleNamespace(scene=scene),
        object=None,
        view_layer=types.SimpleNamespace(objects=types.SimpleNamespace(active=None), update=lambda: None),
        evaluated_depsgraph_get=lambda: None)
    bpy._created = created

    bmesh = types.ModuleType('bmesh')
    mathutils = types.ModuleType('mathutils')
    mathutils.Vector = lambda t: t
    return bpy, bmesh, mathutils


class _Scene:
    def __init__(self, name):
        self.name = name
        self.collection = types.SimpleNamespace(children=_Link())
        self.unit_settings = types.SimpleNamespace(system='', scale_length=1.0, length_unit='')
        self.use_fake_user = False
        self._p = {}
    def __setitem__(self, k, v): self._p[k] = v
    def __getitem__(self, k): return self._p[k]


def main():
    bpy, bmesh, mathutils = build_stubs()
    sys.modules['bpy'] = bpy
    sys.modules['bmesh'] = bmesh
    sys.modules['mathutils'] = mathutils

    text = SRC.read_text(encoding='utf-8')
    cut = text.index('# Evaluated mesh export')
    ns = {'__name__': '__dryrun__', '__file__': str(SRC)}
    exec(compile(text[:cut], str(SRC), 'exec'), ns)

    parts = ns['PRINT']
    print(f'executed {len(parts)} part definitions, {len(bpy._created)} primitives created\n')
    print(f'{"PART":34s} {"PER ROBOT":>9s} {"x3":>4s}  WALL')
    seen, problems = set(), []
    total = 0
    for o in parts:
        pid = o['PART_ID']
        qty = o['QTY_PER_ROBOT']
        if pid in seen:
            problems.append(f'duplicate part id {pid}')
        seen.add(pid)
        if qty < 1:
            problems.append(f'{pid} has quantity {qty}')
        if not o['ASSEMBLY_NOTE'].strip():
            problems.append(f'{pid} has no assembly note')
        total += qty * 3
        print(f'{pid:34s} {qty:>9d} {qty * 3:>4d}  {o["DESIGN_MIN_WALL_MM"]}')
    print(f'\n{total} printed pieces for three robots')
    for pr in problems:
        print('  !', pr)
    print('\nDRY RUN OK — geometry still unverified; run Blender.' if not problems else '\nPROBLEMS FOUND')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
