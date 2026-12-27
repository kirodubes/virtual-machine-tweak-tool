"""The window body: the shared top row, a search field above the page sidebar, and the pages."""

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gtk

import vmt_header
import vmt_pages
import vmt_premium
import vmt_tabs
from vmt_i18n import _

SIDEBAR_WIDTH = 190
# Place the window opens on (--page <place>); Set up when unset or unknown
START_PAGE = None
# the pages of before 26.12-12, for --page
OLD_NAMES = {"qemu": "setup/qemu", "virtualbox": "setup/virtualbox", "isos": "new", "maintenance": "clean", "leftovers": "clean"}


def _pages():
    """(id, title, subtitle, content, {tab: words the search finds it with}) in sidebar order; "" = the page itself."""
    points = vmt_premium.feature_points()

    def premium(page_id):
        return lambda: vmt_premium.PremiumFeaturePage(page_id, points[page_id])

    # the working pages first, then what Premium adds, in Premium's own order
    return [
        ("setup", _("Set up"), _("The programs that run your virtual machines. One of the two is enough."), lambda: vmt_tabs.Tabs((
            ("qemu", "QEMU + virt-manager", vmt_pages.qemu_page), ("virtualbox", "VirtualBox", vmt_pages.virtualbox_page)), vmt_pages.first_program()),
         {"qemu": "qemu kvm libvirt virt-manager virtual machine network",
          "virtualbox": "virtualbox oracle vbox virtual machine dkms kernel modules headers"}),
        ("status", _("Status"), _("What this computer has, and where things are."), vmt_pages.StatusPage,
         {"": "status version kernel processor bios logs folders"}),
        ("machines", _("Machines"), _("Start your virtual machines, open them, shut them down or remove them."), premium("machines"),
         {"": "machines start stop run open shut down turn off reset reboot restart resume pause console remove delete premium"}),
        ("new", _("ISO files"), _("Pick an ISO file, and it starts in a new virtual machine."), premium("new"),
         {"": "iso isos download install create new machine kiro kirotux kib builder folder start premium"}),
        ("profiles", _("Profiles"), _("Sets of choices for a machine that installs itself."), premium("profiles"),
         {"": "profiles automatic installation unattended btrfs ext4 xfs user keyboard language autologin premium"}),
        ("clean", _("Clean up"), _("Free disk space: remove machines you no longer need, and files that were left behind."), premium("clean"),
         {"": "maintenance remove delete clean all machines virtualbox qemu disk space leftovers orphans unused files vdi qcow2 premium"}),
    ]


def start_place():
    """The page that works here."""
    return "setup"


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
    contents = {}
    pages = {page_id: (title, subtitle, maker) for page_id, title, subtitle, maker, _words in _pages()}

    def show(page_id):
        # Pages are built when first opened: they read the system
        if page_id not in contents:
            title, subtitle, maker = pages[page_id]
            contents[page_id] = maker()
            stack.add_named(page_frame(title, subtitle, contents[page_id]), page_id)
        stack.set_visible_child_name(page_id)

    rows = []
    for page_id, title, subtitle, _maker, tabs in _pages():
        row = Gtk.ListBoxRow()
        row.page_id = page_id
        # {tab: text that is searched}; the title and the line below it belong to the whole page
        row.words = {tab: words.lower() for tab, words in tabs.items()}
        row.about = f"{title} {subtitle}".lower()
        label = Gtk.Label(label=title, xalign=0)
        label.set_margin_top(6)
        label.set_margin_bottom(6)
        label.set_margin_start(6)
        row.set_child(label)
        listbox.append(row)
        rows.append(row)

    listbox.set_filter_func(lambda row: _found(row, search.get_text().strip().lower()))
    search.connect("search-changed", lambda _entry: _on_search(listbox, search, rows, contents))
    listbox.connect("row-selected", lambda _box, row: show(row.page_id) if row else None)

    def go(place):
        page_id, _slash, tab = OLD_NAMES.get(place, place).partition("/")
        row = next((r for r in rows if r.page_id == page_id), None)
        if row is None:
            return None
        # a page that the search hides cannot be selected
        search.set_text("")
        listbox.invalidate_filter()
        listbox.select_row(row)
        content = contents[page_id]
        return content.open(tab) if isinstance(content, vmt_tabs.Tabs) else content

    vmt_tabs.set_opener(go)
    controller = Gtk.ShortcutController()
    controller.set_scope(Gtk.ShortcutScope.GLOBAL)
    controller.add_shortcut(Gtk.Shortcut(
        trigger=Gtk.ShortcutTrigger.parse_string("<Control>f"),
        action=Gtk.CallbackAction.new(lambda *_args: search.grab_focus() or True),
    ))
    window.add_controller(controller)

    if go(START_PAGE or start_place()) is None:
        go(start_place())
    window.set_child(root)


def _found(row, query):
    return query in row.about or any(query in words for words in row.words.values())


def _on_search(listbox, search, rows, contents):
    listbox.invalidate_filter()
    query = search.get_text().strip().lower()
    if not query:
        return
    selected = listbox.get_selected_row()
    if selected is None or not _found(selected, query):
        selected = next((r for r in rows if _found(r, query)), None)
        if selected is None:
            return
        listbox.select_row(selected)
    content = contents[selected.page_id]
    if isinstance(content, vmt_tabs.Tabs) and query not in selected.words[content.now]:
        tab = next((t for t, words in selected.words.items() if query in words), None)
        if tab:
            content.open(tab)
