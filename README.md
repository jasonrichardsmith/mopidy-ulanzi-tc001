# mopidy-ulanzi-tc001

[![Latest PyPI version](https://img.shields.io/pypi/v/mopidy-ulanzi-tc001)](https://pypi.org/p/mopidy-ulanzi-tc001)
[![CI build status](https://img.shields.io/github/actions/workflow/status/jasonrichardsmith/mopidy-ulanzi-tc001/ci.yml)](https://github.com/jasonrichardsmith/mopidy-ulanzi-tc001/actions/workflows/ci.yml)
[![Test coverage](https://img.shields.io/codecov/c/gh/jasonrichardsmith/mopidy-ulanzi-tc001)](https://codecov.io/gh/jasonrichardsmith/mopidy-ulanzi-tc001)

Mopidy extension to display current song and control Mopidy from Ulanzi TC001


## Installation

Install by running:

```sh
python3 -m pip install mopidy-ulanzi-tc001
```

See https://mopidy.com/ext/ for alternative installation methods.


## Configuration

Before starting Mopidy, you must add configuration for
mopidy-ulanzi-tc001 to your Mopidy configuration file:

```ini
[ulanzi_tc001]
enabled = true
mqtt_broker = localhost
mqtt_port = 1883
mqtt_username =
mqtt_password =
mqtt_topic = awtrix/notify
```


## Project resources

- [Source code](https://github.com/jasonrichardsmith/mopidy-ulanzi-tc001)
- [Issues](https://github.com/jasonrichardsmith/mopidy-ulanzi-tc001/issues)
- [Releases](https://github.com/jasonrichardsmith/mopidy-ulanzi-tc001/releases)


## Development

### Set up development environment

Clone the repo using, e.g. using [gh](https://cli.github.com/):

```sh
gh repo clone jasonrichardsmith/mopidy-ulanzi-tc001
```

Enter the directory, and install dependencies using [uv](https://docs.astral.sh/uv/):

```sh
cd mopidy-ulanzi-tc001/
uv sync
```

### Running tests

To run all tests and linters in isolated environments, use
[tox](https://tox.wiki/):

```sh
tox
```

To only run tests, use [pytest](https://pytest.org/):

```sh
pytest
```

To format the code, use [ruff](https://docs.astral.sh/ruff/):

```sh
ruff format .
```

To check for lints with ruff, run:

```sh
ruff check .
```

To check for type errors, use [pyright](https://microsoft.github.io/pyright/):

```sh
pyright .
```

### Setup before first release

Before the first release, you must [enable trusted publishing on
PyPI](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/)
so that the `release.yml` GitHub Action can create the PyPI project and publish
releases to PyPI.

When following the instructions linked above, use the following values in the
form at PyPI:

- Publisher: GitHub
- PyPI project name: `mopidy-ulanzi-tc001`
- Owner: `jasonrichardsmith`
- Repository name: `mopidy-ulanzi-tc001`
- Workflow name: `release.yml`
- Environment name: `pypi` (must match environment name in `release.yml`)

### Making a release

To make a release to PyPI, go to the project's [GitHub releases
page](https://github.com/jasonrichardsmith/mopidy-ulanzi-tc001/releases)
and click the "Draft a new release" button.

In the "choose a tag" dropdown, select the tag you want to release or create a
new tag, e.g. `v0.1.0`. Add a title, e.g. `v0.1.0`, and a description of the changes.

Decide if the release is a pre-release (alpha, beta, or release candidate) or
should be marked as the latest release, and click "Publish release".

Once the release is created, the `release.yml` GitHub Action will automatically
build and publish the release to
[PyPI](https://pypi.org/project/mopidy-ulanzi-tc001/).


## Credits

- Original author: [Jason Smith](https://github.com/jasonrichardsmith)
- Current maintainer: [Jason Smith](https://github.com/jasonrichardsmith)
- [Contributors](https://github.com/jasonrichardsmith/mopidy-ulanzi-tc001/graphs/contributors)
