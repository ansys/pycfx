# Copyright (C) 2023 - 2027 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# Copyright (c) 2025 -  ANSYS, Inc. All rights reserved.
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

"""Topology API for CFX pre/post processing sessions.

Region enumeration delegates to backend locator queries. Other CFX server
operations are not implemented yet and raise ``NotImplementedError``.
"""

from enum import Enum, IntEnum
from itertools import accumulate

from ansys.cfx.core.common.flobject import to_python_name


class AdjacencyOrdering(str, Enum):
    """Ordering with respect to a surface region."""

    MINUS = "minus"
    PLUS = "plus"
    NONE = "none"

    def __str__(self) -> str:
        return self.value


class ElementType(IntEnum):
    """The type of a particular element."""

    POLYHEDRON = 34
    HEXAHEDRON = 11
    WEDGE = 12
    TETRAHEDRON = 10
    PYRAMID = 13


class FaceElementType(IntEnum):
    """The type of a particular face element."""

    POLYGON = 33
    QUAD = 16
    TRIANGLE = 14


class PathAndAdjacencyOrdering:
    """Pair of surface region path and adjacency ordering."""

    def __init__(self, path: str, ordering: AdjacencyOrdering):
        """Create the path/ordering pair."""
        self._path = path
        self._ordering = ordering

    @property
    def path(self) -> str:
        """Return the surface region path."""
        return self._path

    @property
    def ordering(self) -> AdjacencyOrdering:
        """Return the ordering."""
        return self._ordering


class VolumeRegion:
    """Volume region associated with a command/query backend."""

    def __init__(self, backend: object, volume_region_path: str):
        """Create a local reference to a volume region."""
        self._backend = backend
        self._path = volume_region_path

    @property
    def path(self) -> str:
        """Return the volume region path."""
        return self._path

    @property
    def name(self) -> str:  # pragma: no cover
        """Return the name of the volume region."""
        raise NotImplementedError("Volume region names are not implemented for CFX.")

    def _closure(self) -> list[PathAndAdjacencyOrdering]:  # pragma: no cover
        raise NotImplementedError("Volume region closure is not implemented for CFX.")

    def closure(self) -> list[tuple[AdjacencyOrdering, "SurfaceRegion"]]:
        """Return the surface regions adjacent to the volume region."""
        return [
            (path_adj.ordering, SurfaceRegion(self._backend, path_adj.path))
            for path_adj in self._closure()
        ]

    def size(self) -> int:  # pragma: no cover
        """Return the size of this volume region."""
        raise NotImplementedError("Volume region size is not implemented for CFX.")

    def get_element_type(self, cell_: int) -> ElementType:  # pragma: no cover
        """Return the type of a particular element."""
        raise NotImplementedError("Cell element types are not implemented for CFX.")

    def get_element_types(self) -> list[ElementType]:  # pragma: no cover
        """Return the types of all elements."""
        raise NotImplementedError("Cell element types are not implemented for CFX.")


class SurfaceRegion:
    """Surface region associated with a command/query backend."""

    def __init__(self, backend: object, surface_region_path: str):
        """Create a local reference to a surface region."""
        self._backend = backend
        self._path = surface_region_path
        self._geometry: tuple[list[int], list[float]] | None = None

    @property
    def path(self) -> str:
        """Return the surface region path."""
        return self._path

    @property
    def name(self) -> str:  # pragma: no cover
        """Return the name of the surface region."""
        raise NotImplementedError("Surface region names are not implemented for CFX.")

    def _settings_steps(self) -> list[tuple[str, ...]] | None:
        if not self._path.startswith("/"):
            return None
        steps = []
        for component in self._path[1:].split("/"):
            label, separator, instance = component.partition(":")
            if not label or (separator and not instance):
                return None
            child = to_python_name(label)
            steps.append((child, instance) if separator else (child,))
        return steps

    @property
    def settings_path(self) -> tuple[str, ...] | None:
        """Return settings path segments, or None for a malformed engine path."""
        steps = self._settings_steps()
        if steps is None:
            return None
        root = getattr(self._backend, "python_name", None)
        prefix = (root,) if root else ()
        return prefix + tuple(part for step in steps for part in step)

    def _surface_query(self, query_name: str):
        steps = self._settings_steps()
        if steps is None:
            raise ValueError(f"Invalid surface region path {self._path!r}")
        node = self._backend
        for child, *instance in steps:
            node = getattr(node, child, None)
            if node is None:
                raise ValueError(f"No settings child {child!r} for surface region {self._path!r}")
            if instance:
                node = node[instance[0]]
        query = getattr(node, query_name, None)
        if not callable(query):
            raise NotImplementedError(
                f"Surface region {self._path!r} does not support {query_name}"
            )
        return query

    def adjacent_volume_region(self, ordering: AdjacencyOrdering) -> VolumeRegion:
        """Return the volume region on the given side of this surface region."""
        return VolumeRegion(self._backend, self._adjacent_volume_region(ordering))

    def _adjacent_volume_region(self, ordering: AdjacencyOrdering) -> str:  # pragma: no cover
        raise NotImplementedError("Surface region adjacency is not implemented for CFX.")

    def has_adjacent_volume_region(self, ordering: AdjacencyOrdering) -> bool:  # pragma: no cover
        """Return whether a volume region is adjacent on the given side."""
        raise NotImplementedError("Surface region adjacency is not implemented for CFX.")

    def geometry(self) -> tuple[list[int], list[float]]:
        """Return cached surface geometry as offsets and node coordinates."""
        if self._geometry is None:
            nodes, sizes = self._surface_query("get_surface_geometry")()
            self._geometry = (list(accumulate(sizes)), nodes)
        return self._geometry

    def get_field(
        self, fields, field_name, AdjacencyOrdering: AdjacencyOrdering = AdjacencyOrdering.MINUS
    ):  # pragma: no cover
        """Return surface region field values."""
        raise NotImplementedError("Surface region field queries are not implemented for CFX.")

    def centroids(
        self, ordering: AdjacencyOrdering = AdjacencyOrdering.MINUS
    ) -> list[float]:  # pragma: no cover
        """Return the face centroids for the given ordering."""
        raise NotImplementedError("Surface region centroids are not implemented for CFX.")

    def size(self) -> int:
        """Return the size of this surface region."""
        return self._surface_query("get_surface_num_of_elements")()

    def get_element_type(self, face_: int) -> FaceElementType:  # pragma: no cover
        """Return the type of a particular face element."""
        raise NotImplementedError("Face element types are not implemented for CFX.")

    def get_element_types(self) -> list[FaceElementType]:  # pragma: no cover
        """Return the types of all face elements."""
        raise NotImplementedError("Face element types are not implemented for CFX.")


class NodeSet:
    """Node set associated with a command/query backend."""

    def __init__(self, backend: object, nid: int):
        """Create a local reference to a node set."""
        self._backend = backend
        self._id = nid

    @property
    def id(self) -> int:
        """Return the node set ID."""
        return self._id


class Topology:
    """Access topology through a supplied command/query backend."""

    def __init__(self, backend: object):
        """Create the topology interface without contacting the server."""
        self._backend = backend

    def get_volume_region(self, path: str) -> VolumeRegion:
        """Return a local reference to a volume region with the given path."""
        return VolumeRegion(self._backend, path)

    def get_surface_region(self, path: str) -> SurfaceRegion:
        """Return a local reference to a surface region with the given path."""
        return SurfaceRegion(self._backend, path)

    def create_node_set(
        self,
        nid: int,
        volume_region_path: str,
        surface_regions: list[PathAndAdjacencyOrdering] | None = None,
    ) -> NodeSet:
        """Create a node set from a volume region or surface regions."""
        if surface_regions is not None:
            self._create_node_set_from_surface_regions(nid, volume_region_path, surface_regions)
        else:
            self._create_node_set_from_volume_region(nid, volume_region_path)
        return self.get_node_set(nid)

    def get_node_set(self, nid: int) -> NodeSet:
        """Return a local reference to a node set with the given ID."""
        return NodeSet(self._backend, nid)

    def node_set_exists(self, nid: int) -> bool:
        """Return whether the node set exists."""
        return self._node_set_exists(nid)

    def delete_node_set(self, nid: int) -> None:
        """Delete the node set with the given ID."""
        self._delete_node_set(nid)

    @property
    def all_volume_region_paths(self) -> list[str]:
        """Return the paths of all volume regions."""
        return self._backend.get_all_volume_locator_paths()

    @property
    def all_surface_region_paths(self) -> list[str]:
        """Return the paths of all surface regions."""
        return self._backend.get_all_surface_locator_paths()

    @property
    def all_node_set_ids(self) -> list[int]:  # pragma: no cover
        """Return the IDs of all node sets."""
        raise NotImplementedError("Node set enumeration is not implemented for CFX.")

    def _create_node_set_from_volume_region(
        self, nid: int, volume_region_path: str
    ) -> None:  # pragma: no cover
        raise NotImplementedError("Node set creation is not implemented for CFX.")

    def _create_node_set_from_surface_regions(
        self, nid: int, volume_region_path: str, surface_regions: list[PathAndAdjacencyOrdering]
    ) -> None:  # pragma: no cover
        raise NotImplementedError("Node set creation is not implemented for CFX.")

    def _delete_node_set(self, nid: int) -> None:  # pragma: no cover
        raise NotImplementedError("Node set deletion is not implemented for CFX.")

    def _node_set_exists(self, nid: int) -> bool:  # pragma: no cover
        raise NotImplementedError("Node set lookup is not implemented for CFX.")
