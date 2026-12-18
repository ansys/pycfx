# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
#
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

from unittest.mock import Mock, patch

import numpy as np
import pytest

from ansys.cfx.core.locations import (
    Cutline,
    DerivedLocations,
    Isosurface,
    NodalVolume,
    NodalVolumeComponent,
    Slice,
    Surface,
    SurfaceComponent,
    SurfaceSlice,
    Volume,
    VolumeComponent,
    get_points_and_faces,
    get_points_and_faces_from_indices,
)
from ansys.cfx.core.mesh import AdjacencyOrdering, PathAndAdjacencyOrdering, Topology
from ansys.cfx.core.session_pre import PreProcessing
from ansys.cfx.core.utils.cfx_version import CFXVersion


@pytest.mark.cfx_version(">=27.2.0")
def test_static_mixer_surface_geometry(pre_load_static_mixer_case: PreProcessing):
    pre = pre_load_static_mixer_case
    if pre.get_cfx_version() < CFXVersion.v272:
        pytest.skip("Boundary geometry requires Release 27.2 or later.")

    mesh = pre.mesh()
    paths = mesh.all_surface_region_paths
    assert paths
    for path in paths:
        region = mesh.get_surface_region(path)
        offsets, coordinates = region.geometry()
        assert region.size() == len(offsets) > 0

        faces, points = get_points_and_faces((offsets, coordinates))
        assert points.shape == (offsets[-1], 3)
        np.testing.assert_array_equal(points.ravel(), coordinates)
        start = 0
        for index, end in enumerate(offsets):
            assert end - start >= 3
            assert faces[index + start : index + end + 1] == [end - start, *range(start, end)]
            start = end
        assert len(faces) == len(offsets) + len(points)


@pytest.mark.parametrize(
    "region_property, query_name",
    [
        ("all_volume_region_paths", "get_all_volume_locator_paths"),
        ("all_surface_region_paths", "get_all_surface_locator_paths"),
    ],
)
@pytest.mark.parametrize(
    "paths",
    [
        [],
        ["/mesh/Static Mixer/zones/second", "/mesh/Other Mesh/zones/first"],
    ],
)
def test_region_enumeration_queries_backend(region_property, query_name, paths):
    backend = Mock(spec_set=["get_all_volume_locator_paths", "get_all_surface_locator_paths"])
    query = getattr(backend, query_name)
    query.return_value = paths
    topology = Topology(backend=backend)

    assert getattr(topology, region_property) == paths

    query.assert_called_once_with()


@pytest.mark.parametrize(
    "region_property, query_name",
    [
        ("all_volume_region_paths", "get_all_volume_locator_paths"),
        ("all_surface_region_paths", "get_all_surface_locator_paths"),
    ],
)
def test_region_enumeration_propagates_backend_error(region_property, query_name):
    backend = Mock(spec_set=["get_all_volume_locator_paths", "get_all_surface_locator_paths"])
    query = getattr(backend, query_name)
    error = RuntimeError("Locator query failed")
    query.side_effect = error

    with pytest.raises(RuntimeError, match="Locator query failed") as exc_info:
        getattr(Topology(backend=backend), region_property)

    assert exc_info.value is error
    query.assert_called_once_with()


@pytest.mark.parametrize(
    "convert, offsets, points, expected_faces",
    [
        (
            get_points_and_faces,
            [3, 7],
            [
                [0.0, 0.0, 0.0],
                [1.0, 0.0, 0.0],
                [0.0, 1.0, 0.0],
                [0.0, 0.0, 1.0],
                [1.0, 0.0, 1.0],
                [1.0, 1.0, 1.0],
                [0.0, 1.0, 1.0],
            ],
            [3, 0, 1, 2, 4, 3, 4, 5, 6],
        ),
        (
            get_points_and_faces_from_indices,
            [0, 2, 1, 0, 3, 2],
            [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [1.0, 1.0, 0.0], [0.0, 1.0, 0.0]],
            [3, 0, 2, 1, 3, 0, 3, 2],
        ),
        (get_points_and_faces, [], [], []),
        (get_points_and_faces_from_indices, [], [], []),
    ],
)
def test_surface_conversion(convert, offsets, points, expected_faces):
    coordinates = [coordinate for point in points for coordinate in point]

    faces, actual_points = convert((offsets, coordinates))

    assert faces == expected_faces
    assert actual_points.shape == (len(points), 3)
    np.testing.assert_array_equal(actual_points, np.array(points).reshape(-1, 3))


@pytest.fixture
def boundary_surface_region():
    backend = Mock(spec_set=["flow"])
    path = "/FLOW:Flow Analysis 1/DOMAIN:Default Domain/BOUNDARY:in.1"
    boundary = Mock()
    backend.flow = {
        "Flow Analysis 1": Mock(domain={"Default Domain": Mock(boundary={"in.1": boundary})})
    }
    return Topology(backend=backend).get_surface_region(path=path), boundary


def test_surface_region_geometry_converts_sizes_and_caches(boundary_surface_region):
    surface_region, boundary = boundary_surface_region
    nodes = [float(i) for i in range(21)]
    boundary.get_surface_geometry.return_value = (nodes, [3, 4])

    assert surface_region.geometry() == ([3, 7], nodes)
    assert surface_region.geometry() == ([3, 7], nodes)
    boundary.get_surface_geometry.assert_called_once_with()


def test_surface_region_size_returns_backend_face_total(boundary_surface_region):
    surface_region, boundary = boundary_surface_region
    boundary.get_surface_num_of_elements.return_value = 17

    assert surface_region.size() == 17
    boundary.get_surface_num_of_elements.assert_called_once_with()


def test_surface_region_size_rejects_unknown_settings_child():
    surface_region = Topology(backend=object()).get_surface_region(
        path="/mesh/Static Mixer/faces/inlet"
    )
    with pytest.raises(ValueError, match="No settings child 'mesh'"):
        surface_region.size()


@pytest.mark.parametrize("available,missing", [("geometry", "size"), ("size", "geometry")])
def test_surface_queries_walk_backend_and_check_each_capability(available, missing):
    results = {"geometry": ([3], [0.0] * 9), "size": 1}
    queries = {"geometry": "get_surface_geometry", "size": "get_surface_num_of_elements"}
    surface = Mock(spec_set=[queries[available]])
    query = getattr(surface, queries[available])
    query.return_value = ([0.0] * 9, [3]) if available == "geometry" else 1
    backend = Mock(python_name="results", mesh=Mock(user_surface={"Cut:A.1": surface}))
    region = Topology(backend).get_surface_region("/MESH/USER SURFACE:Cut:A.1")

    assert region.settings_path == ("results", "mesh", "user_surface", "Cut:A.1")
    assert getattr(region, available)() == results[available]
    query.assert_called_once_with()
    with pytest.raises(NotImplementedError, match=queries[missing]):
        getattr(region, missing)()


def test_region_adjacency_preserves_paths():
    backend = object()
    volume_region = Topology(backend=backend).get_volume_region(
        path="/mesh/Static Mixer/cells/fluid"
    )
    adjacent_regions = [
        PathAndAdjacencyOrdering("/mesh/Static Mixer/faces/inlet", AdjacencyOrdering.MINUS),
        PathAndAdjacencyOrdering("/mesh/Other Mesh/faces/inlet", AdjacencyOrdering.PLUS),
    ]

    with patch.object(volume_region, "_closure", return_value=adjacent_regions):
        closure = volume_region.closure()

    assert [(ordering, region.path) for ordering, region in closure] == [
        (AdjacencyOrdering.MINUS, "/mesh/Static Mixer/faces/inlet"),
        (AdjacencyOrdering.PLUS, "/mesh/Other Mesh/faces/inlet"),
    ]
    for ordering, surface_region in closure:
        assert surface_region._backend is backend
        with patch.object(
            surface_region, "_adjacent_volume_region", return_value=volume_region.path
        ) as get_adjacent:
            adjacent_volume_region = surface_region.adjacent_volume_region(ordering)
        get_adjacent.assert_called_once_with(ordering)
        assert adjacent_volume_region.path == "/mesh/Static Mixer/cells/fluid"
        assert adjacent_volume_region._backend is backend


def test_surface_components_pass_paths_and_selections():
    backend = object()
    topology = Topology(backend=backend)
    components = [
        SurfaceComponent(
            topology.get_surface_region(path="/mesh/Static Mixer/faces/inlet"),
            AdjacencyOrdering.MINUS,
            [0, 2],
        ),
        SurfaceComponent(
            topology.get_surface_region(path="/mesh/Other Mesh/faces/inlet"),
            AdjacencyOrdering.PLUS,
        ),
    ]

    with patch.object(Surface, "_create_surface", autospec=True, return_value=None) as create:
        surface = DerivedLocations(backend=backend).create_surface("surface", components)

    assert surface._backend is backend
    create.assert_called_once()
    instance, name, regions, selections = create.call_args.args
    assert instance is surface
    assert name == "surface"
    assert [(region.path, region.ordering) for region in regions] == [
        ("/mesh/Static Mixer/faces/inlet", AdjacencyOrdering.MINUS),
        ("/mesh/Other Mesh/faces/inlet", AdjacencyOrdering.PLUS),
    ]
    assert selections == [[0, 2], None]


def test_volume_components_pass_paths_and_selections():
    backend = object()
    topology = Topology(backend=backend)
    components = [
        VolumeComponent(topology.get_volume_region(path="/mesh/Static Mixer/cells/fluid"), [1, 3]),
        VolumeComponent(topology.get_volume_region(path="/mesh/Other Mesh/cells/fluid")),
    ]

    with patch.object(Volume, "_create_volume", autospec=True, return_value=None) as create:
        volume = DerivedLocations(backend=backend).create_volume("volume", components)

    assert volume._backend is backend
    create.assert_called_once_with(
        volume,
        "volume",
        ["/mesh/Static Mixer/cells/fluid", "/mesh/Other Mesh/cells/fluid"],
        [[1, 3], None],
    )


@pytest.mark.parametrize(
    "surface_regions",
    [
        None,
        [],
        [PathAndAdjacencyOrdering("/mesh/Static Mixer/faces/inlet", AdjacencyOrdering.MINUS)],
    ],
)
def test_node_set_creation_uses_region_paths_and_keeps_node_set_id(surface_regions):
    backend = object()
    topology = Topology(backend=backend)
    volume_region_path = "/mesh/Static Mixer/cells/fluid"
    with (
        patch.object(topology, "_create_node_set_from_volume_region") as from_cell,
        patch.object(topology, "_create_node_set_from_surface_regions") as from_faces,
    ):
        node_set = topology.create_node_set(
            nid=7, volume_region_path=volume_region_path, surface_regions=surface_regions
        )

    if surface_regions is None:
        from_cell.assert_called_once_with(7, volume_region_path)
        from_faces.assert_not_called()
    else:
        from_faces.assert_called_once_with(7, volume_region_path, surface_regions)
        from_cell.assert_not_called()
    assert node_set.id == 7
    assert node_set._backend is backend

    with patch.object(
        NodalVolume, "_create_nodal_volume", autospec=True, return_value=None
    ) as create:
        volume = DerivedLocations(backend=backend).create_nodal_volume(
            "nodes", [NodalVolumeComponent(node_set, [0, 1])]
        )
    assert volume._backend is backend
    create.assert_called_once_with(volume, "nodes", [7], [[0, 1]])


@pytest.mark.parametrize(
    "factory, geometry_type, create_method, args",
    [
        ("add_slice", Slice, "_add_slice", ("slice", "volume", (0, 0, 0), (0, 0, 1))),
        ("add_cutline", Cutline, "_add_cutline", ("line", "volume", (0, 0, 0), (1, 0, 0))),
        (
            "add_surface_slice",
            SurfaceSlice,
            "_add_surface_slice",
            ("slice", "surface", (0, 0, 0), (0, 0, 1)),
        ),
        (
            "add_isosurface",
            Isosurface,
            "_create_isosurface",
            ("iso", "volume", "Pressure", 1.0),
        ),
    ],
)
def test_derived_geometry_preserves_backend(factory, geometry_type, create_method, args):
    backend = object()
    geometry = DerivedLocations(backend=backend)

    with patch.object(geometry_type, create_method, autospec=True, return_value=None) as create:
        derived = getattr(geometry, factory)(*args)

    assert derived._backend is backend
    create.assert_called_once_with(derived, *args)


@pytest.mark.parametrize(
    "operation",
    [
        lambda topology, geometry: topology.get_surface_region("/mesh/faces/inlet").get_field(
            object(), "Pressure"
        ),
        lambda topology, geometry: topology.create_node_set(1, "/mesh/cells/fluid"),
        lambda topology, geometry: topology.create_node_set(1, "/mesh/cells/fluid", []),
        lambda topology, geometry: geometry.add_slice("slice", "volume", (0, 0, 0), (0, 0, 1)),
        lambda topology, geometry: geometry.create_surface(
            "surface",
            [
                SurfaceComponent(
                    topology.get_surface_region("/mesh/faces/inlet"), AdjacencyOrdering.MINUS
                )
            ],
        ),
    ],
)
def test_server_operations_are_explicitly_unimplemented(operation):
    backend = object()

    with pytest.raises(NotImplementedError, match="not implemented for CFX"):
        operation(Topology(backend=backend), DerivedLocations(backend=backend))
