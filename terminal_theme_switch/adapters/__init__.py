"""Adapter contract and discovery.

Adapters are discovered by importing every module in this package and reading
its ``ADAPTER`` attribute, so retiring one is ``rm adapters/<name>.py`` with no
core edit.
"""

import importlib
import pkgutil


class Context:
    """Everything an adapter may touch, passed in rather than imported."""

    def __init__(self, state_dir, config):
        self.state_dir = state_dir
        self.config = config


class Adapter:
    name = ""

    def detect(self, ctx):
        raise NotImplementedError

    def apply(self, ctx, appearance):
        raise NotImplementedError


def load():
    adapters = []
    for info in pkgutil.iter_modules(__path__):
        if info.name.startswith("_"):
            continue
        module = importlib.import_module(f"{__name__}.{info.name}")
        adapter = getattr(module, "ADAPTER", None)
        if adapter is not None:
            adapters.append(adapter)
    return sorted(adapters, key=lambda adapter: adapter.name)
