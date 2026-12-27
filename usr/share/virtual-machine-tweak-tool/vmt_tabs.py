"""Tabs inside a page, and going from one page to another. A place is "page" or "page/tab"."""

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gtk

import vmt_cards

# set by the window: opens a place and returns what is on it
_open = None


def set_opener(opener):
    """The window tells here how a place is opened."""
    global _open
    _open = opener


def go(place):
    """Open a place, as if the user chose it in the menu; returns the widget of that page or tab."""
    return _open(place) if _open else None


class Tabs(Gtk.Box):
    """A row of tabs; each one is only built when it is first opened. tabs = (id, title, maker)."""

    def __init__(self, tabs, first=None):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self._makers = {tab_id: maker for tab_id, _title, maker in tabs}
        self._buttons, self._built = {}, {}
        bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        bar.add_css_class("linked")
        self._stack = Gtk.Stack(vhomogeneous=False, vexpand=True)
        self.append(bar)
        self.append(self._stack)
        self.now = first if first in self._makers else tabs[0][0]
        for tab_id, title, _maker in tabs:
            button = Gtk.ToggleButton(label=title, active=tab_id == self.now)
            if self._buttons:
                button.set_group(self._buttons[tabs[0][0]])
            button.connect("toggled", lambda b, tab_id=tab_id: b.get_active() and self._show(tab_id))
            bar.append(button)
            self._buttons[tab_id] = button
        self._show(self.now)

    def _show(self, tab_id):
        if tab_id not in self._built:
            self._built[tab_id] = self._makers[tab_id]()
            self._stack.add_named(self._built[tab_id], tab_id)
        self.now = tab_id
        self._stack.set_visible_child_name(tab_id)

    def open(self, tab_id):
        """Show this tab, when there is one with that name; returns what is on the tab in view."""
        if tab_id in self._buttons:
            self._buttons[tab_id].set_active(True)
        return self._built[self.now]


class Hint(Gtk.Box):
    """One muted line, and beside it the button that brings the user where it can be solved."""

    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.HORIZONTAL, spacing=12, visible=False)
        self._place = ""
        self._text = vmt_cards.muted("")
        self._button = Gtk.Button(valign=Gtk.Align.CENTER, visible=False)
        self._button.connect("clicked", lambda _widget: go(self._place))
        self.append(self._text)
        self.append(self._button)

    def show_text(self, text, button="", place=""):
        """An empty text hides the line."""
        self._place = place
        self._text.set_text(text)
        self._button.set_label(button)
        self._button.set_visible(bool(button))
        self.set_visible(bool(text))
