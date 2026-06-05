def test_bootstrap_makes_clientpy_importable():
    import isaacsim_connector  # triggers ensure_clientpy_on_path()
    from multiverse_client_py import MultiverseClient, MultiverseMetaData

    assert MultiverseClient is not None
    assert MultiverseMetaData is not None


def test_connector_sets_send_meta_data_locally():
    from isaacsim_connector.connector import MultiverseConnector
    from multiverse_client_py import MultiverseMetaData

    md = MultiverseMetaData(world_name="w", simulation_name="sim")
    c = MultiverseConnector(port="5999", multiverse_meta_data=md)

    req = c.request_meta_data
    req["send"] = {"World_box": ["position", "quaternion"]}
    req["receive"] = {}
    c.request_meta_data = req

    assert c.request_meta_data["send"]["World_box"] == ["position", "quaternion"]
    # logging helpers must not raise
    c.loginfo("hello")
    c.logwarn("careful")
