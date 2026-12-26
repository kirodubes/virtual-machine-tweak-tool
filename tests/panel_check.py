"""Checks what the run panel says for each ending; needs a display: xvfb-run -a python tests/panel_check.py."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "usr/share/virtual-machine-tweak-tool"))

import vmt_cards  # noqa: E402
from gi.repository import GLib, Gtk  # noqa: E402
from vmt_plans import Plan  # noqa: E402

CASES = (
    ("exit 126", "Cancelled: nothing was changed."),
    ("exit 127", "The password was not accepted: nothing was changed."),
    ("echo 'vmt-stop: running'; exit 4", "A virtual machine is still running. Shut it down first, then try again."),
    ("echo broken; exit 1", "Stopped: see the details below."),
    ("echo 'vmt-step: network'; exit 0", "Done."),
)


def main():
    """Run every case and return the number of wrong texts."""
    Gtk.init()
    wrong = 0
    for command, expected in CASES:
        loop = GLib.MainLoop()
        panel = vmt_cards.RunPanel(loop.quit)
        panel.run(Plan(["a step"], ["bash", "-c", command]))
        loop.run()
        found = panel._activity.get_text()
        print("ok  " if found == expected else "WRONG", found)
        wrong += found != expected or panel.busy
    return wrong


if __name__ == "__main__":
    sys.exit(main())
