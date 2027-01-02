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

"""Derived locations API for CFX pre/post processing sessions.

Local surface conversion helpers are available. CFX server operations are not
implemented yet and raise ``NotImplementedError``.
"""

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from ansys.cfx.core.mesh import (
    AdjacencyOrdering,
    NodeSet,
    PathAndAdjacencyOrdering,
    SurfaceRegion,
    VolumeRegion,
)


@dataclass
class SurfaceData:
    """Hold surface geometry and provide faces/points extraction helpers."""

    offsets: list[int]
    coordinates: list[float]
    has_triangles: bool = False

    def get_points(self) -> np.ndarray:
        """Return the points as an (N, 3) array."""
        x = self.coordinates[0::3]
        y = self.coordinates[1::3]
        z = self.coordinates[2::3]
        return np.column_stack((x, y, z))

    def get_faces(self) -> list[int]:
        """Return the faces as a flat, count-prefixed connectivity list."""
        faces = []
        if self.has_triangles:
            for i in range(len(self.offsets) // 3):
                start = i * 3
                faces.extend([3] + self.offsets[start : start + 3])
        else:
            start = 0
            for end in self.offsets:
                faces.extend([end - start] + list(range(start, end)))
                start = end
        return faces

    def faces_and_points(self) -> tuple[list[int], np.ndarray]:
        """Return faces and points as a tuple."""
        return self.get_faces(), self.get_points()


def get_points_and_faces(
    geometry: tuple[list[int], list[float]],
) -> tuple[list[int], np.ndarray]:
    """Return faces and points in PyVista format from cumulative face offsets."""
    return SurfaceData(geometry[0], geometry[1]).faces_and_points()


def get_points_and_faces_from_indices(
    geometry: tuple[list[int], list[float]],
) -> tuple[list[int], np.ndarray]:
    """Return faces and points from triangle vertex indices."""
    return SurfaceData(geometry[0], geometry[1], has_triangles=True).faces_and_points()


class BaseGeometry:
    """Base class for derived geometry."""

    def __init__(self, backend: object, name: str, volume_name: str):
        """Associate the geometry with its command/query backend."""
        self._backend = backend
        self._name = name
        self._volume_name = volume_name
        self._geometry: tuple[list[int], list[float]] | None = None

    @property
    def name(self) -> str:
        """Return the geometry name."""
        return self._name

    @property
    def volume_name(self) -> str:
        """Return the volume name."""
        return self._volume_name

    def geometry(self) -> tuple[list[int], list[float]]:  # pragma: no cover
        """Return geometry in a derived class."""
        raise NotImplementedError("Geometry retrieval must be implemented by a derived class.")

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self._delete()

    def _delete(self) -> None:  # pragma: no cover
        raise NotImplementedError("Geometry deletion must be implemented by a derived class.")


class Slice(BaseGeometry):
    """A planar slice through a volume."""

    def __init__(
        self,
        backend: object,
        name: str,
        volume_name: str,
        point: Sequence[float],
        normal: Sequence[float],
    ):
        """Create the slice on the server."""
        super().__init__(backend, name, volume_name)
        self._add_slice(name, volume_name, point, normal)

    def _delete(self) -> None:
        self._delete_slice(self._name)

    def _add_slice(
        self, name: str, volume_name: str, point: Sequence[float], normal: Sequence[float]
    ) -> None:  # pragma: no cover
        raise NotImplementedError("Slice creation is not implemented for CFX.")

    def _slice_geometry(self, name: str) -> tuple[list[int], list[float]]:  # pragma: no cover
        raise NotImplementedError("Slice geometry is not implemented for CFX.")

    def geometry(self) -> tuple[list[int], list[float]]:
        """Return the slice geometry."""
        return self._slice_geometry(self._name)

    def get_field(self, fields, field_name, node_values: bool = False):  # pragma: no cover
        """Return slice field values."""
        raise NotImplementedError("Slice field queries are not implemented for CFX.")

    def _delete_slice(self, name: str) -> None:  # pragma: no cover
        raise NotImplementedError("Slice deletion is not implemented for CFX.")


class Isosurface(BaseGeometry):
    """An isosurface extracted from a volume."""

    def __init__(
        self,
        backend: object,
        name: str,
        volume_name: str,
        field_name: str,
        value: float,
    ):
        """Create the isosurface on the server."""
        super().__init__(backend, name, volume_name)
        self._field_name = field_name
        self._value = value
        self._create_isosurface(name, volume_name, field_name, value)

    def _delete(self) -> None:
        self._delete_isosurface(self._name)

    def reevaluate(self) -> None:
        """Reevaluate the isosurface."""
        self._reevaluate_isosurface(self._name)

    def _create_isosurface(
        self, name: str, volume_name: str, field_name: str, value: float
    ) -> None:  # pragma: no cover
        raise NotImplementedError("Isosurface creation is not implemented for CFX.")

    def _isosurface_geometry(self, name: str) -> tuple[list[int], list[float]]:  # pragma: no cover
        raise NotImplementedError("Isosurface geometry is not implemented for CFX.")

    def geometry(self) -> tuple[list[int], list[float]]:
        """Return the isosurface geometry."""
        return self._isosurface_geometry(self._name)

    def get_field(self, fields, field_name):  # pragma: no cover
        """Return isosurface field values."""
        raise NotImplementedError("Isosurface field queries are not implemented for CFX.")

    def _reevaluate_isosurface(self, name: str) -> None:  # pragma: no cover
        raise NotImplementedError("Isosurface reevaluation is not implemented for CFX.")

    def _delete_isosurface(self, name: str) -> None:  # pragma: no cover
        raise NotImplementedError("Isosurface deletion is not implemented for CFX.")


class Cutline(BaseGeometry):
    """A cutline through a volume."""

    def __init__(
        self,
        backend: object,
        name: str,
        volume_name: str,
        point1: Sequence[float],
        point2: Sequence[float],
    ):
        """Create the cutline on the server."""
        super().__init__(backend, name, volume_name)
        self._add_cutline(name, volume_name, point1, point2)

    def _delete(self) -> None:
        self._delete_cutline(self._name)

    def _cutline_geometry(self, name: str) -> list[float]:  # pragma: no cover
        raise NotImplementedError("Cutline geometry is not implemented for CFX.")

    def geometry(self) -> tuple[list[int], list[float]]:
        """Return midpoint coordinates from pairs of cell-face samples."""
        coordinates = self._cutline_geometry(self._name)
        n_mid_points = len(coordinates) // 6
        mid_point_coords = []
        for i in range(n_mid_points):
            for j in range(3):
                c1 = coordinates[i * 6 + j]
                c2 = coordinates[i * 6 + 3 + j]
                mid_point_coords.append(0.5 * (c1 + c2))
        offsets = [2 * (i + 1) for i in range(n_mid_points)]
        return offsets, mid_point_coords

    def get_field(self, fields, field_name, node_values: bool = False):  # pragma: no cover
        """Return cutline field values."""
        raise NotImplementedError("Cutline field queries are not implemented for CFX.")

    def _add_cutline(
        self, name: str, volume_name: str, point1: Sequence[float], point2: Sequence[float]
    ) -> None:  # pragma: no cover
        raise NotImplementedError("Cutline creation is not implemented for CFX.")

    def _delete_cutline(self, name: str) -> None:  # pragma: no cover
        raise NotImplementedError("Cutline deletion is not implemented for CFX.")


class SurfaceSlice(BaseGeometry):
    """A planar slice through a surface."""

    def __init__(
        self,
        backend: object,
        name: str,
        surface_name: str,
        point: Sequence[float],
        normal: Sequence[float],
    ):
        """Create the surface slice on the server."""
        self._backend = backend
        self._name = name
        self._surface_name = surface_name
        self._geometry: tuple[list[int], list[float]] | None = None
        self._add_surface_slice(name, surface_name, point, normal)

    def _delete(self) -> None:
        self._delete_surface_slice(self._name)

    def _surface_slice_geometry(self, name: str) -> list[float]:  # pragma: no cover
        raise NotImplementedError("Surface slice geometry is not implemented for CFX.")

    def geometry(self) -> tuple[list[int], list[float]]:
        """Return surface slice coordinates with duplicate samples removed."""
        coordinates = self._surface_slice_geometry(self._name)
        unduplicate = []
        for i in range(0, len(coordinates), 6):
            unduplicate.extend(coordinates[i : i + 3])
        n_points = len(unduplicate) // 3
        offsets = [2 * (i + 1) for i in range(n_points)]
        return offsets, unduplicate

    def get_field(self, fields, field_name):  # pragma: no cover
        """Return surface slice field values."""
        raise NotImplementedError("Surface slice field queries are not implemented for CFX.")

    def _add_surface_slice(
        self, name: str, surface_name: str, point: Sequence[float], normal: Sequence[float]
    ) -> None:  # pragma: no cover
        raise NotImplementedError("Surface slice creation is not implemented for CFX.")

    def _delete_surface_slice(self, name: str) -> None:  # pragma: no cover
        raise NotImplementedError("Surface slice deletion is not implemented for CFX.")


@dataclass
class VolumeComponent:
    """A volume region and an optional element selection."""

    volume_region: VolumeRegion
    selection: list[int] | None = None


class Volume:
    """A three-dimensional region of a mesh."""

    def __init__(self, backend: object, name: str, components: list[VolumeComponent]):
        """Create the volume on the server."""
        self._backend = backend
        self._name = name
        self._create_volume(
            name,
            [component.volume_region.path for component in components],
            [component.selection for component in components],
        )

    def _delete(self) -> None:
        self._delete_volume(self._name)

    @property
    def name(self) -> str:
        """Return the volume name."""
        return self._name

    def _create_volume(
        self, name: str, paths: list[str], selections: list[list[int] | None]
    ) -> None:  # pragma: no cover
        raise NotImplementedError("Volume creation is not implemented for CFX.")

    def _delete_volume(self, name: str) -> None:  # pragma: no cover
        raise NotImplementedError("Volume deletion is not implemented for CFX.")


@dataclass
class SurfaceComponent:
    """A surface region, adjacency ordering, and an optional element selection."""

    surface_region: SurfaceRegion
    ordering: AdjacencyOrdering
    selection: list[int] | None = None


class Surface:
    """A two-dimensional surface of a mesh."""

    def __init__(self, backend: object, name: str, components: list[SurfaceComponent]):
        """Create the surface on the server."""
        self._backend = backend
        self._name = name
        self._create_surface(
            name,
            [
                PathAndAdjacencyOrdering(component.surface_region.path, component.ordering)
                for component in components
            ],
            [component.selection for component in components],
        )

    def _delete(self) -> None:
        self._delete_surface(self._name)

    @property
    def name(self) -> str:
        """Return the surface name."""
        return self._name

    def _create_surface(
        self,
        name: str,
        regions: list[PathAndAdjacencyOrdering],
        selections: list[list[int] | None],
    ) -> None:  # pragma: no cover
        raise NotImplementedError("Surface creation is not implemented for CFX.")

    def _delete_surface(self, name: str) -> None:  # pragma: no cover
        raise NotImplementedError("Surface deletion is not implemented for CFX.")


@dataclass
class NodalVolumeComponent:
    """A node set and an optional node selection."""

    node_set: NodeSet
    selection: list[int] | None = None


class NodalVolume:
    """A region defined by node sets."""

    def __init__(self, backend: object, name: str, components: list[NodalVolumeComponent]):
        """Create the nodal volume on the server."""
        self._backend = backend
        self._name = name
        self._create_nodal_volume(
            name,
            [component.node_set.id for component in components],
            [component.selection for component in components],
        )

    def _delete(self) -> None:
        self._delete_nodal_volume(self._name)

    @property
    def name(self) -> str:
        """Return the nodal volume name."""
        return self._name

    def _create_nodal_volume(
        self, name: str, ids: list[int], selections: list[list[int] | None]
    ) -> None:  # pragma: no cover
        raise NotImplementedError("Nodal volume creation is not implemented for CFX.")

    def _delete_nodal_volume(self, name: str) -> None:  # pragma: no cover
        raise NotImplementedError("Nodal volume deletion is not implemented for CFX.")


class DerivedLocations:
    """Create derived locations through a supplied command/query backend."""

    def __init__(self, backend: object):
        """Create the derived locations interface without contacting the server."""
        self._backend = backend

    def add_slice(
        self, name: str, volume_name: str, point: Sequence[float], normal: Sequence[float]
    ) -> Slice:
        """Create a slice through a volume."""
        return Slice(self._backend, name, volume_name, point, normal)

    def add_cutline(
        self, name: str, volume_name: str, point1: Sequence[float], point2: Sequence[float]
    ) -> Cutline:
        """Create a cutline through a volume."""
        return Cutline(self._backend, name, volume_name, point1, point2)

    def add_surface_slice(
        self, name: str, surface_name: str, point: Sequence[float], normal: Sequence[float]
    ) -> SurfaceSlice:
        """Create a slice through a surface."""
        return SurfaceSlice(self._backend, name, surface_name, point, normal)

    def add_isosurface(
        self, name: str, volume_name: str, field_name: str, value: float
    ) -> Isosurface:
        """Create an isosurface from a field value."""
        return Isosurface(self._backend, name, volume_name, field_name, value)

    def create_volume(self, name: str, components: list[VolumeComponent]) -> Volume:
        """Create a volume from volume region components."""
        return Volume(self._backend, name, components)

    def create_surface(self, name: str, components: list[SurfaceComponent]) -> Surface:
        """Create a surface from surface region components."""
        return Surface(self._backend, name, components)

    def create_nodal_volume(self, name: str, components: list[NodalVolumeComponent]) -> NodalVolume:
        """Create a nodal volume from node set components."""
        return NodalVolume(self._backend, name, components)

    def backend(self) -> object:
        """Return the supplied command/query backend."""
        return self._backend
