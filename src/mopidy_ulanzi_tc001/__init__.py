import json
import logging
import pathlib
from importlib.metadata import version
from threading import Timer

import paho.mqtt.client as mqtt
from mopidy import config, core, ext
from pykka import ThreadingActor

logger = logging.getLogger(__name__)

__version__ = version("mopidy-ulanzi-tc001")


class Extension(ext.Extension):
    dist_name = "Mopidy-Ulanzi-TC001"
    ext_name = "ulanzi_tc001"
    version = __version__

    def get_default_config(self):
        return config.read(pathlib.Path(__file__).parent / "ext.conf")

    def get_config_schema(self):
        schema = super().get_config_schema()
        return schema

    def validate_environment(self):
        pass

    def setup(self, registry):
        registry.add("frontend", UlanziTC001Frontend)


class UlanziTC001Frontend(ThreadingActor, core.CoreListener):
    def __init__(self, config, core):
        super().__init__()
        self.core = core
        self.config = config["ulanzi_tc001"]

        # MQTT settings
        self.mqtt_broker = self.config.get("mqtt_broker", "localhost")
        self.mqtt_port = self.config.get("mqtt_port", 1883)
        self.mqtt_username = self.config.get("mqtt_username")
        self.mqtt_password = self.config.get("mqtt_password")
        self.mqtt_topic = self.config.get("mqtt_topic", "awtrix/notify")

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
        except Exception as e:
            logger.error(f"Failed to connect to MQTT broker: {e}")

        # State tracking
        self.current_track = None
        self.scroll_timer = None

    def on_mqtt_connect(self, client, userdata, flags, rc):
        logger.info(f"Connected to MQTT broker with result code {rc}")
        client.subscribe("awtrix/button/#")

    def on_mqtt_message(self, client, userdata, msg):
        try:
            button = msg.topic.split("/")[-1]

            if button == "left":
                logger.info("Previous track button pressed")
                self.core.playback.previous()
            elif button == "right":
                logger.info("Next track button pressed")
                self.core.playback.next()
            elif button == "click":
                logger.info("Play/Pause button pressed")
                state = self.core.playback.get_state().get()
                if state == core.PlaybackState.PLAYING:
                    self.core.playback.pause()
                else:
                    self.core.playback.play()

        except Exception as e:
            logger.error(f"Error processing MQTT message: {e}")

    def track_playback_started(self, tl_track):
        self.current_track = tl_track.track
        self._send_display_update()

    def track_playback_ended(self, tl_track, time_position):
        self.current_track = None
        self._send_display_update()

    def playback_state_changed(self, old_state, new_state):
        self._send_display_update()

    def _cancel_scroll_timer(self):
        if self.scroll_timer:
            self.scroll_timer.cancel()
            self.scroll_timer = None

    def _send_display_update(self):
        self._cancel_scroll_timer()

        if not self.current_track:
            payload = {
                "text": "",
                "rainbow": False,
                "icon": "",
                "pushIcon": 0,
                "duration": 0,
                "sound": "",
                "repeat": 0,
            }
        else:
            state = self.core.playback.get_state().get()
            artists = ", ".join(artist.name for artist in self.current_track.artists)
            title = self.current_track.name
            full_text = f"{artists} - {title}"

            payload = {
                "text": full_text,
                "rainbow": False,
                "icon": "▶" if state == core.PlaybackState.PLAYING else "⏸",
                "pushIcon": 2,
                "duration": 0,
                "sound": "",
                "repeat": 1,
                "scrollSpeed": 100,
            }

        try:
            self.mqtt_client.publish(self.mqtt_topic, json.dumps(payload))
        except Exception as e:
            logger.error(f"Failed to send MQTT message: {e}")

    def stop(self):
        self._cancel_scroll_timer()
        if self.mqtt_client:
            self.mqtt_client.loop_stop()
            self.mqtt_client.disconnect()
        super().stop()
