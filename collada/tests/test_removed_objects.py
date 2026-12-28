"""Saved documents must contain exactly the objects that are still in the lists."""

import io

import numpy
import pytest

import collada
from collada.geometry import Geometry
from collada.material import Effect, Material
from collada.scene import GeometryNode, MaterialNode, Node, Scene
from collada.source import FloatSource, InputList


def make_document(count):
    mesh = collada.Collada(validate_output=True)
    nodes = []
    for i in range(count):
        effect = Effect('effect%d' % i, [], 'phong')
        material = Material('material%d' % i, 'material%d' % i, effect)
        source = FloatSource('positions%d' % i, numpy.array([0, 0, 0, 1, 0, 0, 0, 1, 0]), ('X', 'Y', 'Z'))
        geometry = Geometry(mesh, 'geometry%d' % i, 'geometry%d' % i, [source])
        inputs = InputList()
        inputs.addInput(0, 'VERTEX', '#positions%d' % i)
        geometry.primitives.append(geometry.createTriangleSet(numpy.array([0, 1, 2]), inputs, 'symbol'))
        mesh.effects.append(effect)
        mesh.materials.append(material)
        mesh.geometries.append(geometry)
        nodes.append(Node('node%d' % i, children=[GeometryNode(geometry)]))
    mesh.scene = Scene('scene', nodes)
    mesh.scenes.append(mesh.scene)
    return mesh


def write(mesh):
    output = io.BytesIO()
    mesh.write(output)
    return output.getvalue()


def load(data):
    return collada.Collada(io.BytesIO(data), validate_output=True)


def ids(objects):
    return [obj.id for obj in objects]


@pytest.mark.parametrize('kept', [[3], [0, 3], [1, 2]])
def test_remove_neighbouring_objects(kept):
    mesh = load(write(make_document(4)))
    mesh.scene.nodes[:] = [mesh.scene.nodes[i] for i in kept]
    for name in ('geometries', 'materials', 'effects'):
        setattr(mesh, name, [getattr(mesh, name)[i] for i in kept])

    mesh = load(write(mesh))
    assert ids(mesh.scene.nodes) == ['node%d' % i for i in kept]
    assert ids(mesh.geometries) == ['geometry%d' % i for i in kept]
    assert ids(mesh.materials) == ['material%d' % i for i in kept]
    assert ids(mesh.effects) == ['effect%d' % i for i in kept]


def test_remove_neighbouring_material_bindings():
    mesh = make_document(1)
    node = mesh.scene.nodes[0].children[0]
    node.materials = [MaterialNode('symbol%d' % i, mesh.materials[0], []) for i in range(4)]
    mesh = load(write(mesh))
    del mesh.scene.nodes[0].children[0].materials[:3]

    mesh = load(write(mesh))
    assert [m.symbol for m in mesh.scene.nodes[0].children[0].materials] == ['symbol3']


def load_two_libraries():
    data = write(make_document(3))
    start = b'<geometry id="geometry1"'
    assert data.count(start) == 1
    return load(data.replace(start, b'</library_geometries><library_geometries>' + start))


def test_several_libraries_of_one_type():
    mesh = load_two_libraries()
    for _ in range(2):
        assert ids(mesh.geometries) == ['geometry0', 'geometry1', 'geometry2']
        mesh = load(write(mesh))


@pytest.mark.parametrize('kept', [[0], [2], [0, 2]])
def test_remove_from_second_library(kept):
    mesh = load_two_libraries()
    mesh.scene.nodes[:] = [mesh.scene.nodes[i] for i in kept]
    mesh.geometries = [mesh.geometries[i] for i in kept]

    mesh = load(write(mesh))
    assert ids(mesh.geometries) == ['geometry%d' % i for i in kept]
