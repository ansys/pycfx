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

import pytest

from ansys.cfx.core.cfx_connection import CFXConnection
from ansys.cfx.core.derived_locations import DerivedLocations
from ansys.cfx.core.session import BaseSession
from ansys.cfx.core.session_pre import PreProcessing
from ansys.cfx.core.topology import Topology
from ansys.cfx.core.utils.cfx_version import CFXVersion


def test_launch_pre(pypre: PreProcessing, pytestconfig):

    # Basic test that Pre has launched and is functional
    mode = pypre.engine_eval.info_query("Engine Mode")
    assert mode == "pre-processing"


@pytest.mark.cfx_version(">=27.2.0")
def test_topology_zone_paths(pre_load_static_mixer_case: PreProcessing):
    session = pre_load_static_mixer_case
    if session.get_cfx_version() < CFXVersion.v272:
        pytest.skip("Topology locator queries require Engine 272 or later.")

    topology = session.topology()
    for paths in (topology.all_cell_zone_paths, topology.all_face_zone_paths):
        assert paths
        assert all(isinstance(path, str) and path for path in paths)


def test_topology_and_derived_locations_use_setup_backend():
    connection = Mock(spec=CFXConnection)
    with patch.object(BaseSession, "__init__", return_value=None):
        session = PreProcessing(connection)
    setup = object()
    session.setup = setup

    topology = session.topology()
    derived_locations = session.derived_locations()

    assert isinstance(topology, Topology)
    assert isinstance(derived_locations, DerivedLocations)
    assert topology._backend is setup
    assert derived_locations.backend() is setup
    assert topology.get_cell_zone(path="/mesh/cells/fluid")._backend is setup
    assert topology.get_face_zone(path="/mesh/faces/inlet")._backend is setup
    assert topology.get_node_set(3)._backend is setup
    assert connection.mock_calls == []
