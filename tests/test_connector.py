def test_bootstrap_makes_clientpy_importable():
    import isaacsim_connector  # triggers ensure_clientpy_on_path()
    from multiverse_client_py import MultiverseClient, MultiverseMetaData

    assert MultiverseClient is not None
    assert MultiverseMetaData is not None
