from mopidy_ulanzi_tc001 import Extension


def test_get_default_config() -> None:
    ext = Extension()

    config = ext.get_default_config()

    assert "[ulanzi_tc001]" in config
    assert "enabled = true" in config


def test_get_config_schema() -> None:
    ext = Extension()

    schema = ext.get_config_schema()

    assert schema is not None


def test_ext_name() -> None:
    assert Extension.ext_name == "ulanzi_tc001"


def test_dist_name() -> None:
    assert Extension.dist_name == "Mopidy-Ulanzi-TC001"
