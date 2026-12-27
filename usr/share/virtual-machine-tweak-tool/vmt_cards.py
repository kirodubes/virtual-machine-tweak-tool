"""Shared pieces of the pages: check rows and the panel that runs a plan."""

import re
import subprocess
import threading

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import GLib, Gtk

import vmt_plans
from vmt_i18n import N_, _
from vmt_info import info_button
from vmt_spinner import Spinner

# pkexec's own exit codes
PROMPT_CLOSED = 126
NOT_ALLOWED = 127
_PACMAN_ACTION = re.compile(r"^\((\d+)/(\d+)\) (installing|upgrading|reinstalling|removing|downgrading) (\S+)")
_PACMAN_DOWNLOAD = re.compile(r"^\s*(\S+?)-[^-\s]+-[^-\s]+-(?:x86_64|any)\s+downloading")
_ACTIONS = {
    "installing": N_("Installing {pkg} ({n} of {total})"),
    "reinstalling": N_("Installing {pkg} ({n} of {total})"),
    "upgrading": N_("Updating {pkg} ({n} of {total})"),
    "downgrading": N_("Updating {pkg} ({n} of {total})"),
    "removing": N_("Removing {pkg} ({n} of {total})"),
}


def to_window(function, *args):
    """Call function in the GTK thread, soon."""
    # Not idle_add's own priority: drawing goes before it, so with the spinner turning on a busy computer the
    # page stayed on "Waiting for your password" for seconds after the work was done (picard, 2026-12-26)
    GLib.idle_add(function, *args, priority=GLib.PRIORITY_DEFAULT)


def activity_for(line):
    """A short "what is happening now" text for one line of helper or pacman output, or None."""
    if line.startswith("vmt-step: "):
        text = vmt_plans.STEP_TEXTS.get(line.split(": ", 1)[1].strip())
        return _(text) if text else None
    m = _PACMAN_ACTION.match(line)
    if m:
        n, total, action, pkg = m.groups()
        return _(_ACTIONS[action]).format(pkg=pkg, n=n, total=total)
    m = _PACMAN_DOWNLOAD.match(line)
    if m:
        return _("Downloading {pkg}…").format(pkg=m.group(1))
    if "Install DKMS modules" in line or line.startswith("==> dkms install"):
        return _("Building the kernel modules, this can take a few minutes…")
    if line.startswith(":: Running post-transaction hooks"):
        return _("Finishing up…")
    return None


def muted(text):
    """A wrapping, dimmed label."""
    label = Gtk.Label(label=text, xalign=0, wrap=True)
    label.add_css_class("dim-label")
    return label


def clear(box):
    """Remove every child of a box."""
    while child := box.get_first_child():
        box.remove(child)


def check_row(title, ok, detail, answers=None, action=None):
    """One check: a mark, the name with its i, what was found, and a button when there is an action (text, function)."""
    box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
    box.add_css_class("vmt-row")
    # A text mark, not an icon: "ok" icons are missing from several icon themes
    mark = Gtk.Label(label="\u2713" if ok else "!")
    mark.add_css_class("vmt-mark")
    mark.add_css_class("vmt-ok" if ok else "vmt-missing")
    box.append(mark)
    text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, hexpand=True)
    head = Gtk.Label(xalign=0)
    head.set_markup(f"<b>{GLib.markup_escape_text(title)}</b>")
    title_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
    title_row.append(head)
    if answers:
        title_row.append(info_button(title, answers))
    text.append(title_row)
    text.append(muted(detail))
    box.append(text)
    if action:
        button = Gtk.Button(label=action[0], valign=Gtk.Align.CENTER)
        button.connect("clicked", lambda _widget: action[1]())
        box.append(button)
    return box


class RunPanel(Gtk.Box):
    """A live line of what happens now, plus a Details panel with the full output."""

    def __init__(self, on_done):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6, visible=False)
        self._on_done = on_done
        self._stop_reason = None
        self.busy = False
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self._spinner = Spinner()
        self._activity = Gtk.Label(xalign=0, wrap=True)
        row.append(self._spinner)
        row.append(self._activity)
        self.append(row)
        self._output = Gtk.TextView(editable=False, monospace=True, cursor_visible=False,
                                    wrap_mode=Gtk.WrapMode.WORD_CHAR)
        self._scroll = Gtk.ScrolledWindow(min_content_height=200, child=self._output)
        bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        label = Gtk.Label(xalign=0, hexpand=True)
        label.set_markup("<b>" + GLib.markup_escape_text(_("Details")) + "</b>")
        self._toggle = Gtk.Button(label=_("Hide"))
        self._toggle.connect("clicked", self._on_toggle)
        bar.append(label)
        bar.append(self._toggle)
        self.append(bar)
        self.append(self._scroll)

    def _on_toggle(self, _widget):
        shown = not self._scroll.get_visible()
        self._scroll.set_visible(shown)
        self._toggle.set_label(_("Hide") if shown else _("Show"))

    def _set_activity(self, text, busy=True):
        self._activity.set_text(text)
        self._spinner.set_spinning(busy)
        return False

    def _append(self, text):
        buf = self._output.get_buffer()
        buf.insert(buf.get_end_iter(), text)
        self._output.scroll_to_iter(buf.get_end_iter(), 0, False, 0, 0)
        return False

    def run(self, plan):
        """Run the plan's command off the GTK thread."""
        self.busy = True
        self._stop_reason = None
        listing = "\n".join(f"{n}. {step}" for n, step in enumerate(plan.steps, 1))
        self._output.get_buffer().set_text(_("This runs, in order:") + "\n" + listing + "\n\n")
        self._set_activity(_("Waiting for your password…"))
        self.set_visible(True)
        threading.Thread(target=self._work, args=(plan.argv,), daemon=True).start()

    def _work(self, argv):
        proc = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
        for line in proc.stdout:
            if line.startswith("vmt-stop: "):
                self._stop_reason = line.split(": ", 1)[1].strip()
                continue
            text = activity_for(line)
            # the reader sees the step's own text, not the marker
            to_window(self._append, f"\n==> {text}\n" if text and line.startswith("vmt-step: ") else line)
            if text:
                to_window(self._set_activity, text)
        to_window(self._finish, proc.wait())

    def _finish(self, code):
        self.busy = False
        if code == 0:
            text = _("Done.")
        elif code == PROMPT_CLOSED:
            text = _("Cancelled: nothing was changed.")
        elif code == NOT_ALLOWED:
            text = _("The password was not accepted: nothing was changed.")
        elif self._stop_reason == "running":
            text = _("A virtual machine is still running. Shut it down first, then try again.")
        else:
            text = _("Stopped: see the details below.")
        self._set_activity(text, False)
        self._on_done()
        return False
