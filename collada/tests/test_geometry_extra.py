"""Geometry writes preserve mesh-level extension data."""

import io

import numpy

import collada
from collada.common import tag


XML = b'''<COLLADA xmlns="http://www.collada.org/2005/11/COLLADASchema" version="1.4.1">
<asset><created>2026-01-01T00:00:00Z</created><modified>2026-01-01T00:00:00Z</modified></asset>
<library_geometries><geometry id="g" name="g"><mesh>
<source id="p"><float_array count="9" id="coords">0 0 0 1 0 0 0 1 0</float_array>
<technique_common><accessor source="#coords" count="3" stride="3">
<param name="X" type="float"/><param name="Y" type="float"/><param name="Z" type="float"/>
</accessor></technique_common></source>
<vertices id="v"><input semantic="POSITION" source="#p"/></vertices>
<triangles count="1"><input semantic="VERTEX" source="#v" offset="0"/><p>0 1 2</p></triangles>
<extra id="robot-extra"><technique profile="ROBOT"><part>elbow</part></technique></extra>
<extra id="cad-extra"><technique profile="CAD"><group>arm</group></technique></extra>
</mesh></geometry></library_geometries><scene/>
</COLLADA>'''


def test_geometry_save_preserves_mesh_extras():
    document = collada.Collada(io.BytesIO(XML), validate_output=True)
    geometry = document.geometries[0]
    mesh = geometry.xmlnode.find(tag('mesh'))
    extras = mesh.findall(tag('extra'))
    extras[0].find(f"{tag('technique')}/{tag('part')}").text = 'wrist'

    # Replacing the triangle must put the new primitive before both extensions.
    inputs = collada.source.InputList()
    inputs.addInput(0, 'VERTEX', '#v')
    geometry.primitives[:] = [geometry.createLineSet(numpy.array([0, 2]), inputs)]

    for _ in range(2):
        output = io.BytesIO()
        document.write(output)
        assert mesh.findall(tag('extra')) == extras

        document = collada.Collada(io.BytesIO(output.getvalue()), validate_output=True)
        mesh = document.geometries[0].xmlnode.find(tag('mesh'))
        assert [child.tag for child in mesh] == [tag('source'), tag('vertices'), tag('lines'), tag('extra'), tag('extra')]
        extras = mesh.findall(tag('extra'))
        assert [(extra.get('id'), extra[0].get('profile'), extra[0][0].text) for extra in extras] == [
            ('robot-extra', 'ROBOT', 'wrist'), ('cad-extra', 'CAD', 'arm')
        ]
