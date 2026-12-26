"""The window body: the shared top row, a search field above the page sidebar, and the pages."""

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gtk

import vmt_header
import vmt_pages
import vmt_premium
from vmt_i18n import _

SIDEBAR_WIDTH = 190
# Page id the window opens on (--page <id>, for screenshots); the first page when unset or unknown
START_PAGE = None


def _pages():
    """(id, title, subtitle, English search words, content) in sidebar order."""
    points = vmt_premium.feature_points()

    def premium(page_id):
        return lambda: vmt_premium.PremiumFeaturePage(page_id, points[page_id])

    # the working pages first, then what Premium adds, in Premium's own order
    return [
        ("qemu", "QEMU + virt-manager", _("Fast virtual machines with the virtualization built into Linux."),
         "qemu kvm libvirt virt-manager virtual machine network", vmt_pages.qemu_page),
        ("virtualbox", "VirtualBox", _("Virtual machines with Oracle VirtualBox, the same as on Windows."),
         "virtualbox oracle vbox virtual machine dkms kernel modules headers", vmt_pages.virtualbox_page),
        ("status", _("Status"), _("What this computer has, and where things are."),
         "status version kernel processor bios logs folders", vmt_pages.StatusPage),
        ("isos", _("ISOs"), _("Your ISO files in one list. Pick one, and it starts in a new virtual machine."),
         "iso isos install create new machine kiro kirotux kib builder folder start premium", premium("isos")),
        ("profiles", _("Profiles"), _("Sets of choices for a machine that installs itself."),
         "profiles automatic installation unattended btrfs ext4 xfs user keyboard language autologin premium", premium("profiles")),
        ("machines", _("Machines"), _("Start your virtual machines, open them, shut them down or reset them."),
         "machines start stop run open shut down turn off reset reboot restart resume pause console premium", premium("machines")),
        ("maintenance", _("Maintenance"), _("All your virtual machines in one list. Remove some, or all of them, in one go."),
         "maintenance remove delete clean all machines virtualbox qemu disk space premium", premium("maintenance")),
        ("leftovers", _("Leftovers"), _("Disk files that no virtual machine uses any more. They only take up space."),
         "leftovers orphans unused disk files space clean vdi qcow2 storage pools folders premium", premium("leftovers")),
    ]


def _margins(box, size=18):
    for side in ("top", "bottom", "start", "end"):
        getattr(box, f"set_margin_{side}")(size)


def page_frame(title, subtitle, content):
    """A page: title as a heading, one muted line, then the controls (scrolls when long)."""
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    _margins(box)
    heading = Gtk.Label(label=title, xalign=0)
    heading.add_css_class("vmt-page-title")
    muted = Gtk.Label(label=subtitle, xalign=0, wrap=True)
    muted.add_css_class("dim-label")
    box.append(heading)
    box.append(muted)
    box.append(content)
    scroller = Gtk.ScrolledWindow(vexpand=True, hexpand=True)
    scroller.set_child(box)
    return scroller


def build(window):
    """Put the top row, the search field, the sidebar and the page stack into the main window."""
    root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    root.append(vmt_header.build_header(window))
    body = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, vexpand=True)
    root.append(body)

    side = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
    side.set_size_request(SIDEBAR_WIDTH, -1)
    side.set_margin_top(8)
    side.set_margin_start(8)
    side.set_margin_end(8)
    side.set_margin_bottom(8)
    search = Gtk.SearchEntry(placeholder_text=_("Search"))
    side.append(search)
    listbox = Gtk.ListBox(selection_mode=Gtk.SelectionMode.SINGLE)
    listbox.add_css_class("navigation-sidebar")
    side.append(Gtk.ScrolledWindow(vexpand=True, child=listbox, hscrollbar_policy=Gtk.PolicyType.NEVER))
    body.append(side)
    body.append(Gtk.Separator(orientation=Gtk.Orientation.VERTICAL))

    stack = Gtk.Stack(hexpand=True, vexpand=True)
    body.append(stack)
    haystack = {}
    built = set()

    def show(page_id):
        # Pages are built when first opened: they read the system
        if page_id not in built:
            content = makers[page_id]()
            built.add(page_id)
            stack.add_named(page_frame(titles[page_id], subtitles[page_id], content), page_id)
        stack.set_visible_child_name(page_id)

    titles, subtitles, makers, rows = {}, {}, {}, []
    for page_id, title, subtitle, words, maker in _pages():
        titles[page_id], subtitles[page_id], makers[page_id] = title, subtitle, maker
        row = Gtk.ListBoxRow()
        row.page_id = page_id
        label = Gtk.Label(label=title, xalign=0)
        label.set_margin_top(6)
        label.set_margin_bottom(6)
        label.set_margin_start(6)
        row.set_child(label)
        listbox.append(row)
        rows.append(row)
        haystack[row] = f"{title} {subtitle} {words}".lower()

    listbox.set_filter_func(lambda row: search.get_text().strip().lower() in haystack[row])
    search.connect("search-changed", lambda _entry: _on_search(listbox, search, rows, haystack))
    listbox.connect("row-selected", lambda _box, row: show(row.page_id) if row else None)

    controller = Gtk.ShortcutController()
    controller.set_scope(Gtk.ShortcutScope.GLOBAL)
    controller.add_shortcut(Gtk.Shortcut(
        trigger=Gtk.ShortcutTrigger.parse_string("<Control>f"),
        action=Gtk.CallbackAction.new(lambda *_args: search.grab_focus() or True),
    ))
    window.add_controller(controller)

    listbox.select_row(next((r for r in rows if r.page_id == START_PAGE), rows[0]))
    window.set_child(root)


def _on_search(listbox, search, rows, haystack):
    listbox.invalidate_filter()
    selected = listbox.get_selected_row()
    query = search.get_text().strip().lower()
    if selected is None or query not in haystack[selected]:
        first = next((r for r in rows if query in haystack[r]), None)
        if first is not None:
            listbox.select_row(first)

