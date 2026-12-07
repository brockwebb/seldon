"""SEL-175: the reach recorder's process hook directory (`sitecustomize.py`). This file exists so that setuptools'
`packages.find` ships the directory with the package; nothing imports it. `seldon.core.gate_reach.HOOK_DIR` names the
directory, which the recorder puts first on each unit's `PYTHONPATH`."""
