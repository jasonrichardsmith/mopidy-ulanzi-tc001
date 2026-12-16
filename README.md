# mopidy-ulanzi-tc001

[![Latest PyPI version](https://img.shields.io/pypi/v/mopidy-ulanzi-tc001)](https://pypi.org/p/mopidy-ulanzi-tc001)
[![CI build status](https://img.shields.io/github/actions/workflow/status/jasonrichardsmith/mopidy-ulanzi-tc001/ci.yml)](https://github.com/jasonrichardsmith/mopidy-ulanzi-tc001/actions/workflows/ci.yml)
[![Test coverage](https://img.shields.io/codecov/c/gh/jasonrichardsmith/mopidy-ulanzi-tc001)](https://codecov.io/gh/jasonrichardsmith/mopidy-ulanzi-tc001)

Mopidy extension to display the current track on a Ulanzi TC001 smart clock and control playback from its buttons.


## Requirements

- A Ulanzi TC001 running the [AWTRIX](https://blueforcer.github.io/awtrix3/) firmware
- An MQTT broker accessible by both Mopidy and the clock


## Installation

```sh
python3 -m pip install mopidy-ulanzi-tc001
```


## Configuration

Add the following to your Mopidy configuration file:

```ini
[ulanzi_tc001]
enabled = true
mqtt_broker = localhost
mqtt_port = 1883
mqtt_username =
mqtt_password =
mqtt_topic = awtrix/notify
```

| Option | Default | Description |
|---|---|---|
| `mqtt_broker` | `localhost` | Hostname or IP of your MQTT broker |
| `mqtt_port` | `1883` | Port of your MQTT broker |
| `mqtt_username` | _(empty)_ | MQTT username, if your broker requires authentication |
| `mqtt_password` | _(empty)_ | MQTT password, if your broker requires authentication |
| `mqtt_topic` | `awtrix/notify` | The AWTRIX notify topic for your clock. Change the prefix (`awtrix`) if you have configured a custom device prefix in the AWTRIX settings. |


## Usage

### Display

While a track is playing the clock shows the artist and title, scrolling if the
text is too long to fit. A ▶ icon is shown while playing and ⏸ while paused.
The display clears when playback stops.

### Button controls

| Button | Short press | Long press |
|---|---|---|
| Left | Previous track | Lower volume |
| Right | Next track | Raise volume |
| Middle | Play / Pause | — |

A press held for more than 2 seconds becomes a long press. While the button is
held the volume changes continuously in steps of 3%, updating the clock display
as it goes. The clock shows the word **Volume** with a progress bar indicating
the current level.

Releasing the button stops the volume change. After 3 seconds of no volume
activity the display returns to showing the current track.


## Project resources

- [Source code](https://github.com/jasonrichardsmith/mopidy-ulanzi-tc001)
- [Issues](https://github.com/jasonrichardsmith/mopidy-ulanzi-tc001/issues)
- [Releases](https://github.com/jasonrichardsmith/mopidy-ulanzi-tc001/releases)


## Development

### Set up development environment

Clone the repo using [gh](https://cli.github.com/):

```sh
gh repo clone jasonrichardsmith/mopidy-ulanzi-tc001
```

Install dependencies using [uv](https://docs.astral.sh/uv/):

```sh
cd mopidy-ulanzi-tc001/
uv sync
```

### Running tests

Run all tests and linters in isolated environments:

```sh
tox
```

Run only tests:

```sh
pytest
```

Format the code:

```sh
ruff format .
```

Check for lints:

```sh
ruff check .
```

Check for type errors:

```sh
pyright .
```


## Credits

- Original author: [Jason Smith](https://github.com/jasonrichardsmith)
- Current maintainer: [Jason Smith](https://github.com/jasonrichardsmith)
- [Contributors](https://github.com/jasonrichardsmith/mopidy-ulanzi-tc001/graphs/contributors)
