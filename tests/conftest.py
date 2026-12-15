import sys
from unittest.mock import MagicMock


class _FakeActor:
    """Stand-in for pykka.ThreadingActor."""

    def __init__(self, *args, **kwargs):
        pass


class _FakeCoreListener:
    """Stand-in for mopidy.core.CoreListener."""

    def __init__(self, *args, **kwargs):
        pass


class _FakeExtension:
    """Stand-in for mopidy.ext.Extension."""

    def __init__(self, *args, **kwargs):
        pass

    def get_config_schema(self):
        return MagicMock()


# Mopidy 3.x imports pkg_resources at module level, which is not available in
# modern venvs without an explicit setuptools install. Mock out mopidy and pykka
# so tests can import our extension without needing the full stack installed.
mopidy_mock = MagicMock()
mopidy_mock.ext.Extension = _FakeExtension
mopidy_mock.core.CoreListener = _FakeCoreListener
mopidy_mock.core.PlaybackState = MagicMock()
mopidy_mock.config.read = MagicMock(return_value="")
mopidy_mock.config.ConfigSchema = MagicMock()

pykka_mock = MagicMock()
pykka_mock.ThreadingActor = _FakeActor

sys.modules["mopidy"] = mopidy_mock
sys.modules["mopidy.config"] = mopidy_mock.config
sys.modules["mopidy.core"] = mopidy_mock.core
sys.modules["mopidy.ext"] = mopidy_mock.ext
sys.modules["pykka"] = pykka_mock
