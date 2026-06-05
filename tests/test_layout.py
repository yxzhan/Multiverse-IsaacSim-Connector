import numpy as np
import pytest

from isaacsim_connector.layout import (
    prim_path_to_object_name,
    build_name_maps,
    flatten_send_data,
)


def test_prim_path_to_object_name():
    assert prim_path_to_object_name("/World/objects/box") == "World_objects_box"
    assert prim_path_to_object_name("/Robot") == "Robot"


def test_build_name_maps_is_bidirectional():
    paths = ["/World/A", "/World/B"]
    path_to_name, name_to_path = build_name_maps(paths)
    assert path_to_name["/World/A"] == "World_A"
    assert name_to_path["World_A"] == "/World/A"
    assert name_to_path["World_B"] == "/World/B"


def test_flatten_send_data_layout():
    positions = np.array([[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]])
    quaternions = np.array([[1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0]])
    data = flatten_send_data(1.5, positions, quaternions)
    assert data == [1.5, 1.0, 2.0, 3.0, 1.0, 0.0, 0.0, 0.0,
                    4.0, 5.0, 6.0, 0.0, 1.0, 0.0, 0.0]
    assert len(data) == 1 + 7 * 2


def test_flatten_send_data_count_mismatch_raises():
    positions = np.zeros((2, 3))
    quaternions = np.zeros((1, 4))
    with pytest.raises(ValueError, match="mismatch"):
        flatten_send_data(0.0, positions, quaternions)


def test_build_name_maps_raises_on_object_name_collision():
    # "/A/B" and "/A_B" both map to object name "A_B".
    with pytest.raises(ValueError, match="collision"):
        build_name_maps(["/A/B", "/A_B"])
