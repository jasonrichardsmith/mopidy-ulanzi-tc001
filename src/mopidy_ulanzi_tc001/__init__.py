from __future__ import annotations

import json
import logging
import pathlib
from importlib.metadata import version
from threading import Timer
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

# How long a button must be held before it becomes a long-press (seconds).
_LONG_PRESS_THRESHOLD = 2.0

# How often the volume is adjusted while a button is held (seconds).
_VOLUME_REPEAT_INTERVAL = 0.3

# How much the volume changes per repeat tick (percentage points).
_VOLUME_STEP = 3

# How long after the last volume change before the display reverts to the
# track view (seconds).
_VOLUME_DISPLAY_TIMEOUT = 3.0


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

        # Derive the prefix from the topic (everything before the last segment).
        prefix = self.mqtt_topic.rsplit("/", 1)[0]
        self._button_topic: str = f"{prefix}/button/#"
        self._settings_topic: str = f"{prefix}/settings"

        # MQTT client setup
        self.mqtt_client = mqtt.Client()
        self.mqtt_client.on_connect = self.on_mqtt_connect
        self.mqtt_client.on_message = self.on_mqtt_message

        if self.mqtt_username and self.mqtt_password:
            self.mqtt_client.username_pw_set(self.mqtt_username, self.mqtt_password)

        try:
            self.mqtt_client.connect(self.mqtt_broker, self.mqtt_port, 60)
            self.mqtt_client.loop_start()
        except Exception:
            logger.exception("Failed to connect to MQTT broker")

        # Track state
        self.current_track: Any = None

        # Long-press / volume state
        self._press_timers: dict[str, Timer] = {}
        self._volume_timers: dict[str, Timer] = {}
        self._volume_direction: dict[str, int] = {"left": -1, "right": 1}
        self._showing_volume: bool = False
        self._volume_display_timer: Timer | None = None

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @property
    def _playback(self) -> core.PlaybackController:
        assert self.core.playback is not None  # noqa: S101
        return self.core.playback

    @property
    def _mixer(self) -> core.MixerController:
        assert self.core.mixer is not None  # noqa: S101
        return self.core.mixer

    def _cancel_timer(self, timer: Timer | None) -> None:
        if timer is not None:
            timer.cancel()

    def _cancel_volume_display_timer(self) -> None:
        self._cancel_timer(self._volume_display_timer)
        self._volume_display_timer = None

    def _cancel_volume_repeat(self, button: str) -> None:
        t = self._volume_timers.pop(button, None)
        self._cancel_timer(t)

    def _cancel_press_timer(self, button: str) -> None:
        t = self._press_timers.pop(button, None)
        self._cancel_timer(t)

    # ------------------------------------------------------------------
    # MQTT callbacks
    # ------------------------------------------------------------------

    def on_mqtt_connect(
        self,
        client: mqtt.Client,
        _userdata: Any,
        _flags: Any,
        rc: int,
    ) -> None:
        logger.info("Connected to MQTT broker with result code %s", rc)
        client.subscribe(self._button_topic)

    def on_mqtt_message(
        self,
        _client: mqtt.Client,
        _userdata: Any,
        msg: mqtt.MQTTMessage,
    ) -> None:
        try:
            button = msg.topic.split("/")[-1]
            payload = msg.payload.decode().strip()
            pressed = payload == "1"

            if button in ("left", "right"):
                if pressed:
                    self._on_lr_press(button)
                else:
                    self._on_lr_release(button)
            elif button == "click" and pressed:
                logger.info("Play/Pause button pressed")
                state = self._playback.get_state().get()  # pyright: ignore[reportAttributeAccessIssue]
                if state == PlaybackState.PLAYING:
                    self._playback.pause()
                else:
                    self._playback.play()
        except Exception:
            logger.exception("Error processing MQTT message")

    # ------------------------------------------------------------------
    # Button logic
    # ------------------------------------------------------------------

    def _on_lr_press(self, button: str) -> None:
        """Record press time and arm the long-press timer."""
        self._cancel_press_timer(button)
        t = Timer(_LONG_PRESS_THRESHOLD, self._on_long_press, args=(button,))
        self._press_timers[button] = t
        t.start()

    def _on_lr_release(self, button: str) -> None:
        """On release, decide: short press → track skip; long press already handled."""
        if button in self._press_timers:
            # Timer still pending → released before threshold → short press
            self._cancel_press_timer(button)
            self._cancel_volume_repeat(button)
            if button == "left":
                logger.info("Previous track button pressed")
                self._playback.previous()
            else:
                logger.info("Next track button pressed")
                self._playback.next()
        else:
            # Long press ended → stop volume repeat
            self._cancel_volume_repeat(button)
            self._arm_volume_display_timeout()

    def _on_long_press(self, button: str) -> None:
        """Called after the threshold; start repeating volume changes."""
        self._press_timers.pop(button, None)
        logger.info("Long press on %s — starting volume change", button)
        self._showing_volume = True
        self._cancel_volume_display_timer()
        self._do_volume_step(button)

    def _do_volume_step(self, button: str) -> None:
        """Adjust volume by one step, update display, and schedule next tick."""
        direction = self._volume_direction[button]
        try:
            current = self._mixer.get_volume().get()  # pyright: ignore[reportAttributeAccessIssue,reportOptionalMemberAccess]
            if current is None:
                return
            new_vol = max(0, min(100, current + direction * _VOLUME_STEP))
            self._mixer.set_volume(new_vol)  # pyright: ignore[reportArgumentType]
            self._send_volume_display(new_vol)
        except Exception:
            logger.exception("Error adjusting volume")
            return

        # Schedule next tick only if the button is still held
        if button in self._press_timers or button in self._volume_timers:
            return
        t = Timer(_VOLUME_REPEAT_INTERVAL, self._do_volume_step, args=(button,))
        self._volume_timers[button] = t
        t.start()

    def _arm_volume_display_timeout(self) -> None:
        """After volume interaction ends, revert to track display after a delay."""
        self._cancel_volume_display_timer()
        self._volume_display_timer = Timer(
            _VOLUME_DISPLAY_TIMEOUT, self._on_volume_display_timeout
        )
        self._volume_display_timer.start()

    def _on_volume_display_timeout(self) -> None:
        self._showing_volume = False
        self._volume_display_timer = None
        self._send_track_display()

    # ------------------------------------------------------------------
    # CoreListener events
    # ------------------------------------------------------------------

    def track_playback_started(self, tl_track: Any) -> None:
        self.current_track = tl_track.track
        if not self._showing_volume:
            self._send_track_display()

    def track_playback_ended(self, tl_track: Any, time_position: Any) -> None:  # noqa: ARG002
        self.current_track = None
        if not self._showing_volume:
            self._send_track_display()

    def playback_state_changed(self, old_state: Any, new_state: Any) -> None:  # noqa: ARG002
        if not self._showing_volume:
            self._send_track_display()

    # ------------------------------------------------------------------
    # Display helpers
    # ------------------------------------------------------------------

    def _send_volume_display(self, volume: int) -> None:
        """Send the volume bar display to the clock."""
        payload: dict[str, Any] = {
            "text": "Volume",
            "progress": volume,
            "progressC": "#00FF00",
            "progressBC": "#333333",
            "duration": 0,
            "repeat": -1,
            "noScroll": True,
        }
        self._publish(payload)

    def _send_track_display(self) -> None:
        """Send the current track info (or blank) to the clock."""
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

        self._publish(payload)

    def _publish(self, payload: dict[str, Any]) -> None:
        try:
            self.mqtt_client.publish(self.mqtt_topic, json.dumps(payload))
        except Exception:
            logger.exception("Failed to send MQTT message")

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def stop(self) -> None:
        for button in list(self._press_timers):
            self._cancel_press_timer(button)
        for button in list(self._volume_timers):
            self._cancel_volume_repeat(button)
        self._cancel_volume_display_timer()
        if self.mqtt_client:
            self.mqtt_client.loop_stop()
            self.mqtt_client.disconnect()
        super().stop()
