"""WezTerm as an optional, higher-fidelity source.

WezTerm reports "Dark"/"Light" from the window itself. A trigger only passes
that value in system mode, where it is trusted over the OS probe.
"""


def resolve(value):
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in ("dark", "light"):
            return lowered, "wezterm"
    return None
