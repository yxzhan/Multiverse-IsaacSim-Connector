"""ScenePublisher: publish Xform world poses to a Multiverse Server."""
from typing import Dict, List, Optional, Sequence

from pxr import Usd

from multiverse_client_py import MultiverseMetaData

from .connector import MultiverseConnector
from .discovery import discover_xforms
from .layout import build_name_maps, flatten_send_data


class ScenePublisher:
    """Publish world poses (position + quaternion) of all Xform prims under
    ``root_paths`` to a Multiverse Server, TF-broadcaster style.

    Driving is manual: call ``start()`` once, then ``update()`` every sim step.
    """

    def __init__(
        self,
        stage: Usd.Stage,
        root_paths: Sequence[str],
        port: str,
        world_name: str = "world",
        simulation_name: str = "isaacsim",
        server_host: str = "tcp://127.0.0.1",
        server_port: str = "7000",
    ) -> None:
        self._stage = stage
        self._root_paths: List[str] = list(root_paths)
        self._port = str(port)
        self._server_host = server_host
        self._server_port = str(server_port)
        self._meta_data = MultiverseMetaData(
            world_name=world_name,
            simulation_name=simulation_name,
            length_unit="m",
            angle_unit="rad",
            mass_unit="kg",
            time_unit="s",
            handedness="rhs",
        )
        self._connector: Optional[MultiverseConnector] = None
        self._pose_reader = None
        self._prim_paths: List[str] = []
        self._path_to_name: Dict[str, str] = {}

    def start(self) -> None:
        """Connect, discover prims, and handshake."""
        if self._connector is not None:
            raise RuntimeError("ScenePublisher is already started; call stop() first.")
        from .pose_reader import PoseReader  # lazy: Isaac only needed at runtime

        connector = MultiverseConnector(self._port, self._meta_data)
        connector._host = self._server_host
        connector._server_port = self._server_port
        try:
            connector.run()
        except Exception as exc:  # noqa: BLE001 - surface a clear message
            connector.logwarn(
                f"Failed to connect to Multiverse Server at "
                f"{self._server_host}:{self._server_port}: {exc}"
            )
            raise
        self._connector = connector
        self._rebuild(PoseReader)

    def _rebuild(self, pose_reader_cls) -> None:
        """(Re)discover prims, (re)handshake meta data, (re)build PoseReader."""
        assert self._connector is not None
        self._prim_paths = discover_xforms(self._stage, self._root_paths)
        if not self._prim_paths:
            self._connector.logwarn(
                f"No Xform prims found under {self._root_paths}; nothing to publish."
            )
        self._path_to_name, _ = build_name_maps(self._prim_paths)

        request = self._connector.request_meta_data
        request["send"] = {}
        request["receive"] = {}
        for path in self._prim_paths:
            request["send"][self._path_to_name[path]] = ["position", "quaternion"]
        self._connector.request_meta_data = request
        self._connector.send_and_receive_meta_data()

        self._pose_reader = pose_reader_cls(self._prim_paths)

    def update(self) -> None:
        """Read current world poses and publish one frame."""
        if self._connector is None or self._pose_reader is None:
            raise RuntimeError("ScenePublisher.start() must be called before update().")
        if not self._prim_paths:
            return
        try:
            positions, quaternions = self._pose_reader.get_world_poses()
        except Exception as exc:  # noqa: BLE001 - a prim may have vanished; self-heal once
            self._connector.logwarn(
                f"Reading world poses failed ({exc}); rescanning and retrying once."
            )
            self.rescan()
            if not self._prim_paths:
                return
            positions, quaternions = self._pose_reader.get_world_poses()

        sim_time = self._connector.sim_time
        send_data = flatten_send_data(sim_time, positions, quaternions)
        expected = 1 + 7 * len(self._prim_paths)
        if len(send_data) != expected:
            raise ValueError(
                f"send_data length {len(send_data)} != expected {expected}"
            )
        self._connector.send_data = send_data
        self._connector.send_and_receive_data()

    def rescan(self) -> None:
        """Re-discover prims; if the set changed, re-handshake and rebuild."""
        from .pose_reader import PoseReader

        if self._connector is None:
            raise RuntimeError("ScenePublisher.start() must be called before rescan().")
        new_paths = discover_xforms(self._stage, self._root_paths)
        if new_paths == self._prim_paths:
            return
        self._rebuild(PoseReader)

    def stop(self) -> None:
        """Disconnect from the server."""
        if self._connector is not None:
            self._connector.stop()
            self._connector = None
            self._pose_reader = None
