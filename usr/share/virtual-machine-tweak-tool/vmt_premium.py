"""Greyed pages that show what Virtual Machine Tweak Tool Premium adds: words and a picture, never Premium code."""

from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gdk, GLib, Gtk

import vmt_header
from vmt_i18n import _

PREMIUM_NAME = "Virtual Machine Tweak Tool Premium"
PREMIUM_URL = "https://ko-fi.com/s/1ce68b65a9"
# What Premium's Download tab offers: ISO files to choose from, and the names behind them. A test in Premium compares them with its list.
SYSTEMS, NAMES = 110, 59
# A screenshot of each Premium page (Premium's page id), PNG at 1:1 so the text stays sharp; made by Premium's
# tests/premium-shots.sh. Pictures only, no Premium code.
PREMIUM_PICTURES = Path(__file__).resolve().parent / "previews" / "premium"


SLIDE_SECONDS = 5


def picture_files(name):
    """Premium's pictures of one page: name.png, or a series name-1.png, name-2.png, ... in order."""
    single = PREMIUM_PICTURES / f"{name}.png"
    if single.is_file():
        return [single]
    series = [p for p in PREMIUM_PICTURES.glob(f"{name}-*.png") if p.stem.rsplit("-", 1)[1].isdigit()]
    return sorted(series, key=lambda p: int(p.stem.rsplit("-", 1)[1]))


def _picture(path):
    """One screenshot at 1:1 with the Premium badge; a click opens Ko-fi."""
    texture = Gdk.Texture.new_from_filename(str(path))
    picture = Gtk.Picture.new_for_paintable(texture)
    # 1:1, never stretched: GTK scales a picture up to the room it gets, which blurs it
    picture.set_content_fit(Gtk.ContentFit.SCALE_DOWN)
    picture.set_can_shrink(False)
    picture.set_size_request(texture.get_width(), texture.get_height())
    # People click the buttons in the picture; a click that does nothing frustrates, so the picture links to Ko-fi
    badge = Gtk.Label(label=_("Premium"), halign=Gtk.Align.END, valign=Gtk.Align.START, margin_top=8, margin_end=8)
    badge.add_css_class("premium-badge")
    overlay = Gtk.Overlay(child=picture)
    overlay.add_overlay(badge)
    overlay.set_cursor_from_name("pointer")
    overlay.set_tooltip_text(_("A picture of {app}. Click to get it on Ko-fi.").format(app=PREMIUM_NAME))
    click = Gtk.GestureClick()
    click.connect("released", lambda *_args: vmt_header._open_url(overlay, PREMIUM_URL))
    overlay.add_controller(click)
    return overlay


class PictureSlider(Gtk.Box):
    """Several screenshots of one long Premium page: they slide on by themselves, with arrows and dots."""

    def __init__(self, paths):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self._stack = Gtk.Stack(transition_type=Gtk.StackTransitionType.SLIDE_LEFT_RIGHT, transition_duration=400)
        for n, path in enumerate(paths):
            self._stack.add_named(_picture(path), str(n))
        self._count, self._index = len(paths), 0
        self.append(self._stack)
        bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8, halign=Gtk.Align.CENTER)
        back = Gtk.Button(label="\u2039", tooltip_text=_("Previous picture"))
        back.connect("clicked", lambda _w: self._go(self._index - 1))
        bar.append(back)
        self._dots = []
        for n in range(self._count):
            dot = Gtk.Button(label="\u25cf")
            dot.add_css_class("flat")
            dot.add_css_class("vmt-slider-dot")
            dot.connect("clicked", lambda _w, i=n: self._go(i))
            self._dots.append(dot)
            bar.append(dot)
        forward = Gtk.Button(label="\u203a", tooltip_text=_("Next picture"))
        forward.connect("clicked", lambda _w: self._go(self._index + 1))
        bar.append(forward)
        self.append(bar)
        self._go(0)
        # a click on an arrow or dot restarts the count, so the picture someone picked stays a while
        self._timer = None
        self.connect("map", lambda _w: self._start_timer())
        self.connect("unmap", lambda _w: self._stop_timer())

    def _go(self, index):
        self._index = index % self._count
        self._stack.set_visible_child_name(str(self._index))
        for n, dot in enumerate(self._dots):
            if n == self._index:
                dot.add_css_class("vmt-slider-dot-on")
            else:
                dot.remove_css_class("vmt-slider-dot-on")
        if getattr(self, "_timer", None):
            self._start_timer()

    def _start_timer(self):
        self._stop_timer()
        self._timer = GLib.timeout_add_seconds(SLIDE_SECONDS, self._next)

    def _stop_timer(self):
        if self._timer:
            GLib.source_remove(self._timer)
            self._timer = None

    def _next(self):
        self._timer = None
        self._go(self._index + 1)
        self._start_timer()
        return False


def premium_picture(name):
    """The screenshot(s) of Premium's page name, framed with a caption (a slider for a series), or None."""
    paths = picture_files(name)
    if not paths:
        return None
    shown = _picture(paths[0]) if len(paths) == 1 else PictureSlider(paths)
    # a frame and a caption: without them the picture's own sidebar looks like part of this window
    frame = Gtk.Frame(child=shown, halign=Gtk.Align.START, valign=Gtk.Align.START, hexpand=False, vexpand=False)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
    caption = Gtk.Label(label=_("This page in {app}:").format(app=PREMIUM_NAME), xalign=0)
    caption.add_css_class("dim-label")
    box.append(caption)
    box.append(frame)
    return box


def systems_headline():
    """How many systems Premium offers, with the whole list on the wiki."""
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
    title = Gtk.Label(label=_("{count} systems to try without touching your own").format(count=SYSTEMS), xalign=0, wrap=True)
    title.add_css_class("vmt-summary")
    names = Gtk.Label(label=_("{count} names, such as Debian, Fedora, Ubuntu and Linux Mint, many with a choice of desktop.").format(count=NAMES),
                      xalign=0, wrap=True, max_width_chars=90)
    look = Gtk.Button(label=_("See the list of all ISO files"), halign=Gtk.Align.START)
    look.connect("clicked", lambda widget: vmt_header._open_url(widget, vmt_header.HELP_ISOS))
    for widget in (title, names, look):
        box.append(widget)
    return box


class PremiumFeaturePage(Gtk.Box):
    """A Premium page described in words, greyed out, with its picture and the Ko-fi button; reads nothing."""

    def __init__(self, page_id, points):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        if page_id == "new":
            self.append(systems_headline())
        items = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, sensitive=False)
        for point in points:
            items.append(Gtk.Label(label="•  " + point, xalign=0, wrap=True, max_width_chars=90))
        self.append(items)
        note = Gtk.Label(xalign=0, wrap=True, max_width_chars=90)
        note.set_markup("<b>" + GLib.markup_escape_text(_("This page works in {app}.").format(app=PREMIUM_NAME))
                        + "</b> " + GLib.markup_escape_text(_("This free tool only shows what it adds.")))
        self.append(note)
        get = Gtk.Button(label=_("Get Premium on Ko-fi"), halign=Gtk.Align.START)
        get.add_css_class("support-button")
        get.connect("clicked", lambda widget: vmt_header._open_url(widget, PREMIUM_URL))
        self.append(get)
        # below the button: the window is lower than the picture, and nobody scrolls for a button they do not see
        shot = premium_picture(page_id)
        if shot:
            self.append(shot)


def feature_points():
    """What each Premium page adds, in plain words."""
    return {
        "machines": [
            _("Start, open, shut down, reset or remove a virtual machine, with a tab for QEMU and one for VirtualBox."),
            _("Warns you before a start when there is too little free memory, or when a machine of the other program is running."),
            _("Follows what happens elsewhere: a machine you start in virt-manager or VirtualBox shows up by itself."),
            _("Save how a machine is and go back to it in seconds, make a copy, give it more memory or disk, or share a folder with it."),
        ],
        "new": [
            _("All your ISO files in one list: Kiro, your KiroTux editions, the ones you made with Kiro ISO Builder, and any other."),
            _("Pick one, and it starts in a new virtual machine, in QEMU or in VirtualBox, with good settings filled in."),
            _("Downloads the system you choose from the list, and checks every file."),
        ],
        "profiles": [
            _("Let a machine install itself: pick a profile, a language and a keyboard, type a password, and it is ready when you come back."),
            _("For Kiro, KiroTux, Arch Linux with 20 desktops, Linux Mint, Fedora, AlmaLinux, Rocky Linux and Windows 11, also with Linux beside Windows."),
            _("Copy a profile to make your own: file system, user, language, keyboard and more."),
        ],
        "clean": [
            _("Every virtual machine of QEMU and VirtualBox in one list, with the space it takes on your disk."),
            _("Remove the ones you tick, or all of them, in one go. A machine that still runs is switched off first."),
            _("Your ISO files stay, and so does a disk that another machine still needs."),
            _("Finds the disk files that no virtual machine uses any more, with their folder, date and size."),
        ],
    }
