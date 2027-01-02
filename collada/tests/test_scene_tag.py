"""Saving a document only changes the visual scene in the <scene> tag."""

import io

import pytest

import collada
from collada.common import tag


XML = '''<COLLADA xmlns="http://www.collada.org/2005/11/COLLADASchema" version="1.4.1">
<asset><created>2026-01-01T00:00:00Z</created><modified>2026-01-01T00:00:00Z</modified></asset>
<library_visual_scenes><visual_scene id="first"><node id="a"/></visual_scene>
<visual_scene id="second"><node id="b"/></visual_scene></library_visual_scenes>
<library_physics_scenes><physics_scene id="physics"><technique_common/></physics_scene></library_physics_scenes>
%s</COLLADA>'''
EXTRA = '<extra><technique profile="ROBOT"/></extra>'
PHYSICS = '<instance_physics_scene url="#physics"/>'
VISUAL = '<instance_visual_scene url="#first" name="main"/>'


def write_and_load(document):
    output = io.BytesIO()
    document.write(output)
    return collada.Collada(io.BytesIO(output.getvalue()), validate_output=True)


def load(end):
    return collada.Collada(io.BytesIO((XML % end).encode()), validate_output=True)


def children(node):
    return [child.tag.split('}')[1] for child in node]


@pytest.mark.parametrize('end', ['', EXTRA])
def test_save_without_scene_tag(end):
    document = write_and_load(load(end))
    assert document.scene is None
    assert document.xmlnode.find(tag('scene')) is None

    # the new tag goes behind the libraries, but in front of <extra>
    document.scene = document.scenes['second']
    document = write_and_load(document)
    assert document.scene.id == 'second'
    assert children(document.xmlnode.getroot())[3:] == ['scene'] + ['extra'] * bool(end)


@pytest.mark.parametrize('selected', ['first', 'second', None])
def test_save_keeps_rest_of_scene_tag(selected):
    document = load('<scene>%s%s%s</scene>' % (PHYSICS, VISUAL, EXTRA))
    document.scene = document.scenes.get(selected)
    document = write_and_load(document)

    node = document.xmlnode.find(tag('scene'))
    visual = ['instance_visual_scene'] if selected else []
    assert children(node) == ['instance_physics_scene'] + visual + ['extra']
    assert node[0].get('url') == '#physics'
    if selected:
        assert document.scene.id == selected
        assert node[1].get('name') == 'main'


def test_save_adds_visual_scene_behind_physics_scene():
    document = load('<scene>%s%s</scene>' % (PHYSICS, EXTRA))
    assert document.scene is None
    document.scene = document.scenes['first']
    document = write_and_load(document)
    assert document.scene.id == 'first'
    assert children(document.xmlnode.find(tag('scene'))) == [
        'instance_physics_scene', 'instance_visual_scene', 'extra']
