# Copyright (C) 2023 - 2026 Synopsys, Inc. and ANSYS, Inc. All rights reserved.
# Copyright (c) 2025 ANSYS, Inc. All rights reserved.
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

Zone enumeration delegates to backend locator queries. Other CFX server
operations are not implemented yet and raise ``NotImplementedError``.
"""

from enum import Enum, IntEnum
from itertools import accumulate

from ansys.cfx.core.common.flobject import to_python_name


class AdjacencyOrdering(str, Enum):
    """Ordering with respect to a face zone."""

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
    """Pair of face zone path and adjacency ordering."""

    def __init__(self, path: str, ordering: AdjacencyOrdering):
        """Create the path/ordering pair."""
        self._path = path
        self._ordering = ordering

    @property
    def path(self) -> str:
        """Return the face zone path."""
        return self._path

    @property
    def ordering(self) -> AdjacencyOrdering:
        """Return the ordering."""
        return self._ordering


class CellZone:
    """Cell zone associated with a command/query backend."""

    def __init__(self, backend: object, cell_zone_path: str):
        """Create a local reference to a cell zone."""
        self._backend = backend
        self._path = cell_zone_path

    @property
    def path(self) -> str:
        """Return the cell zone path."""
        return self._path

    @property
    def name(self) -> str:
        """Return the name of the cell zone."""
        raise NotImplementedError("Cell zone names are not implemented for CFX.")

    def _closure(self) -> list[PathAndAdjacencyOrdering]:
        raise NotImplementedError("Cell zone closure is not implemented for CFX.")

    def closure(self) -> list[tuple[AdjacencyOrdering, "FaceZone"]]:
        """Return the face zones adjacent to the cell zone."""
        return [
            (path_adj.ordering, FaceZone(self._backend, path_adj.path))
            for path_adj in self._closure()
        ]

    def size(self) -> int:
        """Return the size of this cell zone."""
        raise NotImplementedError("Cell zone size is not implemented for CFX.")

    def get_element_type(self, cell_: int) -> ElementType:
        """Return the type of a particular element."""
        raise NotImplementedError("Cell element types are not implemented for CFX.")

    def get_element_types(self) -> list[ElementType]:
        """Return the types of all elements."""
        raise NotImplementedError("Cell element types are not implemented for CFX.")


class FaceZone:
    """Face zone associated with a command/query backend."""

    def __init__(self, backend: object, face_zone_path: str):
        """Create a local reference to a face zone."""
        self._backend = backend
        self._path = face_zone_path
        self._geometry: tuple[list[int], list[float]] | None = None

    @property
    def path(self) -> str:
        """Return the face zone path."""
        return self._path

    @property
    def name(self) -> str:
        """Return the name of the face zone."""
        raise NotImplementedError("Face zone names are not implemented for CFX.")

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
            raise ValueError(f"Invalid face zone path {self._path!r}")
        node = self._backend
        for child, *instance in steps:
            node = getattr(node, child, None)
            if node is None:
                raise ValueError(f"No settings child {child!r} for face zone {self._path!r}")
            if instance:
                node = node[instance[0]]
        query = getattr(node, query_name, None)
        if not callable(query):
            raise NotImplementedError(f"Face zone {self._path!r} does not support {query_name}")
        return query

    def adjacent_cell_zone(self, ordering: AdjacencyOrdering) -> CellZone:
        """Return the cell zone on the given side of this face zone."""
        return CellZone(self._backend, self._adjacent_cell_zone(ordering))

    def _adjacent_cell_zone(self, ordering: AdjacencyOrdering) -> str:
        raise NotImplementedError("Face zone adjacency is not implemented for CFX.")

    def has_adjacent_cell_zone(self, ordering: AdjacencyOrdering) -> bool:
        """Return whether a cell zone is adjacent on the given side."""
        raise NotImplementedError("Face zone adjacency is not implemented for CFX.")

    def geometry(self) -> tuple[list[int], list[float]]:
        """Return cached surface geometry as offsets and node coordinates."""
        if self._geometry is None:
            nodes, sizes = self._surface_query("get_surface_geometry")()
            self._geometry = (list(accumulate(sizes)), nodes)
        return self._geometry

    def get_field(
        self, fields, field_name, AdjacencyOrdering: AdjacencyOrdering = AdjacencyOrdering.MINUS
    ):
        """Return face zone field values."""
        raise NotImplementedError("Face zone field queries are not implemented for CFX.")

    def centroids(self, ordering: AdjacencyOrdering = AdjacencyOrdering.MINUS) -> list[float]:
        """Return the face centroids for the given ordering."""
        raise NotImplementedError("Face zone centroids are not implemented for CFX.")

    def size(self) -> int:
        """Return the size of this face zone."""
        return self._surface_query("get_surface_num_of_elements")()

    def get_element_type(self, face_: int) -> FaceElementType:
        """Return the type of a particular face element."""
        raise NotImplementedError("Face element types are not implemented for CFX.")

    def get_element_types(self) -> list[FaceElementType]:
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

    def get_cell_zone(self, path: str) -> CellZone:
        """Return a local reference to a cell zone with the given path."""
        return CellZone(self._backend, path)

    def get_face_zone(self, path: str) -> FaceZone:
        """Return a local reference to a face zone with the given path."""
        return FaceZone(self._backend, path)

    def create_node_set(
        self,
        nid: int,
        cell_zone_path: str,
        facezones: list[PathAndAdjacencyOrdering] | None = None,
    ) -> NodeSet:
        """Create a node set from a cell zone or face zones."""
        if facezones is not None:
            self._create_node_set_from_face_zones(nid, cell_zone_path, facezones)
        else:
            self._create_node_set_from_cell_zone(nid, cell_zone_path)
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
    def all_cell_zone_paths(self) -> list[str]:
        """Return the paths of all cell zones."""
        return self._backend.get_all_volume_locator_paths()

    @property
    def all_face_zone_paths(self) -> list[str]:
        """Return the paths of all face zones."""
        return self._backend.get_all_surface_locator_paths()

    @property
    def all_node_set_ids(self) -> list[int]:
        """Return the IDs of all node sets."""
        raise NotImplementedError("Node set enumeration is not implemented for CFX.")

    def _create_node_set_from_cell_zone(self, nid: int, cell_zone_path: str) -> None:
        raise NotImplementedError("Node set creation is not implemented for CFX.")

    def _create_node_set_from_face_zones(
        self, nid: int, cell_zone_path: str, facezones: list[PathAndAdjacencyOrdering]
    ) -> None:
        raise NotImplementedError("Node set creation is not implemented for CFX.")

    def _delete_node_set(self, nid: int) -> None:
        raise NotImplementedError("Node set deletion is not implemented for CFX.")

    def _node_set_exists(self, nid: int) -> bool:
        raise NotImplementedError("Node set lookup is not implemented for CFX.")
