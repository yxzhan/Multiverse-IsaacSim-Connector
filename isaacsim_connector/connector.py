"""Thin MultiverseClient subclass with logging + send/receive helpers."""
from multiverse_client_py import MultiverseClient, MultiverseMetaData


class MultiverseConnector(MultiverseClient):
    """MultiverseClient with concrete logging and simple communicate wrappers."""

    def __init__(self, port: str, multiverse_meta_data: MultiverseMetaData) -> None:
        super().__init__(port, multiverse_meta_data)

    def loginfo(self, message: str) -> None:
        print(f"[isaacsim_connector] INFO: {message}")

    def logwarn(self, message: str) -> None:
        print(f"[isaacsim_connector] WARN: {message}")

    def _run(self) -> None:
        self._connect_and_start()

    def send_and_receive_meta_data(self) -> None:
        self._communicate(True)

    def send_and_receive_data(self) -> None:
        self._communicate(False)
