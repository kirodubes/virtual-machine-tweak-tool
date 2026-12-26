"""Checks the run panel's endings and that a page refreshes itself after Set up; needs a display: xvfb-run -a python tests/panel_check.py."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "usr/share/virtual-machine-tweak-tool"))

import vmt_cards  # noqa: E402
import vmt_pages  # noqa: E402
import vmt_status  # noqa: E402
from gi.repository import GLib, Gtk  # noqa: E402
from vmt_plans import Plan  # noqa: E402

CASES = (
    ("exit 126", "Cancelled: nothing was changed."),
    ("exit 127", "The password was not accepted: nothing was changed."),
    ("echo 'vmt-stop: running'; exit 4", "A virtual machine is still running. Shut it down first, then try again."),
    ("echo broken; exit 1", "Stopped: see the details below."),
    ("echo 'vmt-step: network'; exit 0", "Done."),
)


def marks(page):
    """The text marks of a page's rows, top to bottom."""
    row, found = page._list.get_first_child(), []
    while row:
        found.append(row.get_first_child().get_text())
        row = row.get_next_sibling()
    return found


def page_refreshes():
    """Set up adds the group: the last row must turn from ! to a check mark without a click on Check again."""
    status = vmt_status.Status(packages={"virtualbox": "7", "virtualbox-host-dkms": "7"}, vbox_loaded=True)
    vmt_status.check = lambda: status
    page = vmt_pages.virtualbox_page()
    loop = GLib.MainLoop()
    page.refresh()
    GLib.timeout_add(300, loop.quit)
    loop.run()
    before = marks(page)[-1]
    status.groups_saved = {"vboxusers"}
    page._run(lambda _status: Plan(["a step"], ["true"]))
    GLib.timeout_add(700, loop.quit)
    loop.run()
    after = marks(page)[-1]
    print("ok  " if (before, after) == ("!", "\u2713") else "WRONG", "rights row before and after Set up:", before, after)
    return (before, after) != ("!", "\u2713")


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
    return wrong + page_refreshes()


if __name__ == "__main__":
    sys.exit(main())
