import pathlib

from mopidy_ulanzi_tc001 import Extension

_EXT_CONF = (
    pathlib.Path(__file__).parent.parent / "src" / "mopidy_ulanzi_tc001" / "ext.conf"
)


def test_get_default_config() -> None:
    content = _EXT_CONF.read_text()

    assert "[ulanzi_tc001]" in content
    assert "enabled = true" in content


def test_get_config_schema() -> None:
    ext = Extension()

    schema = ext.get_config_schema()

    assert schema is not None


def test_ext_name() -> None:
    assert Extension.ext_name == "ulanzi_tc001"


def test_dist_name() -> None:
    assert Extension.dist_name == "Mopidy-Ulanzi-TC001"
