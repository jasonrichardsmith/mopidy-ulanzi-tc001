from __future__ import annotations

import json
import logging
import pathlib
from importlib.metadata import version
from typing import Any

import paho.mqtt.client as mqtt
from mopidy import config, core, ext
from pykka import ThreadingActor

try:
    from mopidy.types import PlaybackState
except ImportError:
    PlaybackState = core.PlaybackState  # type: ignore[attr-defined]  # mopidy 3

logger = logging.getLogger(__name__)

__version__ = version("mopidy-ulanzi-tc001")


class Extension(ext.Extension):
    dist_name = "Mopidy-Ulanzi-TC001"
    ext_name = "ulanzi_tc001"
    version = __version__

    def get_default_config(self) -> str:
        return config.read(pathlib.Path(__file__).parent / "ext.conf")

    def get_config_schema(self) -> config.ConfigSchema:
        return super().get_config_schema()

    def validate_environment(self) -> None:
        pass

    def setup(self, registry: ext.Registry) -> None:
        registry.add("frontend", UlanziTC001Frontend)


class UlanziTC001Frontend(ThreadingActor, core.CoreListener):
    def __init__(self, config: dict[str, Any], core: core.Core) -> None:
        super().__init__()
        self.core = core
        self.config = config["ulanzi_tc001"]

        # MQTT settings
        self.mqtt_broker: str = self.config.get("mqtt_broker", "localhost")
        self.mqtt_port: int = self.config.get("mqtt_port", 1883)
        self.mqtt_username: str | None = self.config.get("mqtt_username")
        self.mqtt_password: str | None = self.config.get("mqtt_password")
        self.mqtt_topic: str = self.config.get("mqtt_topic", "awtrix/notify")

        # MQTT client setup
        self.mqtt_client = mqtt.Client()
        self.mqtt_client.on_connect = self.on_mqtt_connect
        self.mqtt_client.on_message = self.on_mqtt_message

        if self.mqtt_username and self.mqtt_password:
            self.mqtt_client.username_pw_set(self.mqtt_username, self.mqtt_password)

        # Connect to MQTT broker
        try:
            self.mqtt_client.connect(self.mqtt_broker, self.mqtt_port, 60)
            self.mqtt_client.loop_start()
        except Exception:
            logger.exception("Failed to connect to MQTT broker")

        # State tracking
        self.current_track: Any = None
        self.scroll_timer = None

    @property
    def _playback(self) -> core.PlaybackController:
        assert self.core.playback is not None  # noqa: S101
        return self.core.playback

    def on_mqtt_connect(
        self,
        client: mqtt.Client,
        _userdata: Any,
        _flags: Any,
        rc: int,
    ) -> None:
        logger.info("Connected to MQTT broker with result code %s", rc)
        client.subscribe("awtrix/button/#")

    def on_mqtt_message(
        self,
        _client: mqtt.Client,
        _userdata: Any,
        msg: mqtt.MQTTMessage,
    ) -> None:
        try:
            button = msg.topic.split("/")[-1]

            if button == "left":
                logger.info("Previous track button pressed")
                self._playback.previous()
            elif button == "right":
                logger.info("Next track button pressed")
                self._playback.next()
            elif button == "click":
                logger.info("Play/Pause button pressed")
                state = self._playback.get_state().get()  # pyright: ignore[reportAttributeAccessIssue]
                if state == PlaybackState.PLAYING:
                    self._playback.pause()
                else:
                    self._playback.play()

        except Exception:
            logger.exception("Error processing MQTT message")

    def track_playback_started(self, tl_track: Any) -> None:
        self.current_track = tl_track.track
        self._send_display_update()

    def track_playback_ended(self, tl_track: Any, time_position: Any) -> None:  # noqa: ARG002
        self.current_track = None
        self._send_display_update()

    def playback_state_changed(self, old_state: Any, new_state: Any) -> None:  # noqa: ARG002
        self._send_display_update()

    def _cancel_scroll_timer(self) -> None:
        if self.scroll_timer:
            self.scroll_timer.cancel()
            self.scroll_timer = None

    def _send_display_update(self) -> None:
        self._cancel_scroll_timer()

        if not self.current_track:
            payload: dict[str, Any] = {
                "text": "",
                "rainbow": False,
                "icon": "",
                "pushIcon": 0,
                "duration": 0,
                "sound": "",
                "repeat": 0,
            }
        else:
            state = self._playback.get_state().get()  # pyright: ignore[reportAttributeAccessIssue]
            artists = ", ".join(artist.name for artist in self.current_track.artists)
            title = self.current_track.name
            full_text = f"{artists} - {title}"

            payload = {
                "text": full_text,
                "rainbow": False,
                "icon": "▶" if state == PlaybackState.PLAYING else "⏸",
                "pushIcon": 2,
                "duration": 0,
                "sound": "",
                "repeat": 1,
                "scrollSpeed": 100,
            }

        try:
            self.mqtt_client.publish(self.mqtt_topic, json.dumps(payload))
        except Exception:
            logger.exception("Failed to send MQTT message")

    def stop(self) -> None:
        self._cancel_scroll_timer()
        if self.mqtt_client:
            self.mqtt_client.loop_stop()
            self.mqtt_client.disconnect()
        super().stop()
