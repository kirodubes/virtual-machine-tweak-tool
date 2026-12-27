"""The three pages: QEMU + virt-manager, VirtualBox and Status."""

import shutil
import subprocess
import threading

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import GLib, Gtk

import vmt_cards
import vmt_explain
import vmt_header
import vmt_plans
import vmt_status
import vmt_vbox_messages
from vmt_i18n import _

# One plan at a time over all pages: pacman cannot run twice
_panels = []


def _processor_rows(status):
    if status.cpu_virtualization:
        detail = _("On")
        if not status.kvm:
            detail = _("On, but Linux does not use it yet. Restart the computer.")
        yield _("Processor virtualization"), status.kvm, detail, vmt_explain.VIRTUALIZATION
    elif status.inside_vm:
        yield (_("Processor virtualization"), False,
               _("This system is itself a virtual machine, and its host does not pass virtualization on."),
               vmt_explain.VIRTUALIZATION)
    else:
        yield (_("Processor virtualization"), False,
               _("Off. Turn it on in the BIOS or UEFI settings: look for VT-x, SVM or Virtualization."),
               vmt_explain.VIRTUALIZATION, (_("Show how"), lambda: vmt_header._open_url(None, vmt_header.HELP_BIOS)))


def _group_row(status, group):
    title = _("Your user's rights")
    if group not in status.groups_saved:
        return title, False, _("Your user is not in the group {group} yet").format(group=group), vmt_explain.GROUP
    if group not in status.groups_active:
        # Nothing left to set up: "!" here contradicted "Ready to use" above it
        return title, True, _("Set. Log out and in again to use them."), vmt_explain.GROUP
    return title, True, _("Your user is in the group {group}").format(group=group), vmt_explain.GROUP


def _missing_row(title, missing):
    if missing:
        return title, False, _("Missing: {pkgs}").format(pkgs=", ".join(missing)), None
    return title, True, _("Installed"), None


def qemu_rows(status):
    """(name, ok, detail, answers) for each check of the QEMU page."""
    yield from _processor_rows(status)
    yield _missing_row(_("Packages"), status.qemu_missing)
    yield (_("Virtual machine service"), status.service, _("On") if status.service else _("Off"),
           vmt_explain.SERVICE)
    if status.network:
        detail = _("On")
    else:
        detail = _("Set. It starts by itself when you open virt-manager.") if status.network_waiting else _("Off")
    yield _("Network for virtual machines"), status.network_ok, detail, vmt_explain.NETWORK
    yield _group_row(status, "libvirt")


def virtualbox_rows(status):
    """(name, ok, detail, answers) for each check of the VirtualBox page."""
    yield from _processor_rows(status)
    installed = "virtualbox" in status.packages
    yield _("VirtualBox"), installed, status.packages.get("virtualbox", _("Not installed")), None
    missing = status.headers_missing
    yield (_("Kernel headers"), not missing,
           _("Missing: {pkgs}").format(pkgs=", ".join(missing)) if missing else _("Installed for every kernel"),
           vmt_explain.HEADERS)
    if status.vbox_loaded:
        detail = _("Loaded")
    elif installed and status.restart_needed:
        detail = _("The kernel was updated. Restart the computer.")
    elif any(k.vbox_module for k in status.kernels if k.release == status.running_kernel):
        detail = _("Built, but not loaded. Press Set up. If that does not help, Secure Boot may block them.")
    else:
        detail = _("Not there for the kernel you use now")
    yield _("VirtualBox kernel modules"), status.vbox_loaded, detail, vmt_explain.MODULES
    yield _group_row(status, "vboxusers")


def first_program():
    """The tab to begin with: the program that is there, QEMU when there is none or both."""
    return "virtualbox" if shutil.which("VBoxManage") and not shutil.which("virsh") else "qemu"


def qemu_advice(status):
    """Is this the program for this user?"""
    if status.vbox_ready and "virt-manager" not in status.packages:
        return _("VirtualBox is ready: you do not need QEMU as well.")
    if status.only_nvidia:
        return _("Best choice for most people. But with your NVIDIA card, desktops that need 3D, such as Hyprland, Niri and Wayfire, can stay black.")
    return _("Best choice for most people: fast, and it runs every Kiro and KiroTux desktop.")


def virtualbox_advice(status):
    """Is this the program for this user?"""
    if status.qemu_ready and "virtualbox" not in status.packages:
        return _("QEMU is ready: you do not need VirtualBox as well.")
    return _("Good if you already use it. Desktops that need 3D, such as Hyprland, Niri and Wayfire, show no picture here.")


class StackPage(Gtk.Box):
    """One way to run virtual machines: its checks, and Set up, Open and Remove."""

    def __init__(self, rows, ready, setup, remove, installed, command, open_label, advice, when_ready=None):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self._rows, self._ready, self._plans = rows, ready, (setup, remove)
        self._installed, self._command, self._when_ready = installed, command, when_ready
        # Premium shows more on this page once the program is there
        self.on_shown = lambda: None
        self._status, self._advise = None, advice
        self._advice = vmt_cards.muted("")
        self._summary = Gtk.Label(xalign=0, wrap=True)
        self._summary.add_css_class("vmt-summary")
        self._list = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        buttons = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self._setup = Gtk.Button(label=_("Set up"))
        self._setup.connect("clicked", lambda _widget: self._run(setup))
        self._open = Gtk.Button(label=open_label)
        self._open.connect("clicked", self._on_open)
        self._remove = Gtk.Button(label=_("Remove"))
        self._remove.connect("clicked", lambda _widget: self._run(remove))
        self._again = Gtk.Button(label=_("Check again"))
        self._again.connect("clicked", lambda _widget: self.refresh())
        for button in (self._setup, self._open, self._remove, self._again):
            buttons.append(button)
        self._remove_note = vmt_cards.muted("")
        # Seen on picard: "KVM: entry failed, hardware error" stopped the QEMU machine, once in eleven tries
        self._both_note = vmt_cards.muted(
            _("Run machines in QEMU or in VirtualBox, not in both at the same time: one of them can suddenly stop."))
        self._panel = vmt_cards.RunPanel(self._on_done)
        _panels.append(self._panel)
        self._setup_note = vmt_cards.muted(_("Set up also updates your whole system first, as Arch Linux requires."))
        for widget in (self._advice, self._summary, self._list, buttons, self._setup_note,
                       self._both_note, self._remove_note, self._panel):
            self.append(widget)
        self._both_note.set_visible(False)
        self._buttons_off()
        # Another page may have changed the system, or be changing it now
        self.connect("map", lambda _widget: self.refresh())

    def _buttons_off(self):
        for button in (self._setup, self._open, self._remove):
            button.set_sensitive(False)

    def refresh(self):
        """Run the checks off the GTK thread, then redraw."""
        if self._status is None:
            self._summary.set_text(_("Checking…"))
        threading.Thread(target=self._check, daemon=True).start()

    def _check(self):
        status = vmt_status.check()
        vmt_cards.to_window(self._show, status)
        if self._when_ready and self._ready(status):
            self._when_ready()

    def _show(self, status):
        self._status = status
        vmt_cards.clear(self._list)
        for row in self._rows(status):
            self._list.append(vmt_cards.check_row(*row))
        self._advice.set_text(self._advise(status))
        ready = self._ready(status)
        self._summary.set_text(_("Ready to use") if ready else _("Not ready yet"))
        self._summary.remove_css_class("vmt-missing" if ready else "vmt-ok")
        self._summary.add_css_class("vmt-ok" if ready else "vmt-missing")
        # The main action follows the state: set up first, open once ready
        main, other = (self._open, self._setup) if ready else (self._setup, self._open)
        main.add_css_class("suggested-action")
        other.remove_css_class("suggested-action")
        self._setup_note.set_visible(not ready)
        removable = self._plans[1](status) is not None
        if removable:
            self._remove_note.set_text(
                _("Remove takes away only what this app added. Your virtual machines and their disks stay."))
        elif self._installed(status):
            self._remove_note.set_text(
                _("This was installed before you used this app, so Remove leaves it alone."))
        else:
            self._remove_note.set_text("")
        self._remove_note.set_visible(bool(self._remove_note.get_text()))
        self._both_note.set_visible("virtualbox" in status.packages and "libvirt" in status.packages)
        busy = any(panel.busy for panel in _panels)
        self._setup.set_sensitive(not busy and not ready)
        self._open.set_sensitive(self._installed(status))
        self._remove.set_sensitive(not busy and removable)
        self.on_shown()
        return False

    def _run(self, make_plan):
        plan = make_plan(self._status)
        if plan is None or any(panel.busy for panel in _panels):
            return
        self._buttons_off()
        self._panel.run(plan)

    def _on_done(self):
        self.refresh()

    def _on_open(self, _widget):
        # Own session: it keeps running when this app closes
        subprocess.Popen([self._command], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True)


def qemu_page():
    """The QEMU + virt-manager page."""
    return StackPage(qemu_rows, lambda s: s.qemu_ready and s.kvm, vmt_plans.setup_qemu, vmt_plans.remove_qemu,
                     lambda s: "virt-manager" in s.packages, "virt-manager", _("Open virt-manager"), qemu_advice)


def virtualbox_page():
    """The VirtualBox page."""
    return StackPage(virtualbox_rows, lambda s: s.vbox_ready and s.cpu_virtualization, vmt_plans.setup_virtualbox,
                     vmt_plans.remove_virtualbox, lambda s: "virtualbox" in s.packages, "VirtualBox",
                     _("Open VirtualBox"), virtualbox_advice, vmt_vbox_messages.off_once)


def status_rows(status):
    """(name, ok, detail, answers) for the Status page."""
    about = _("64-bit, x86_64: for Intel and AMD. ISO files for ARM do not work here.")
    yield _("Processor"), True, f"{status.cpu_name}\n{about}" if status.cpu_name else about, None
    yield from _processor_rows(status)
    yield (_("This computer"), True,
           _("A virtual machine") if status.inside_vm else _("A real computer, not a virtual machine"), None)
    yield _("Kernel in use"), not status.restart_needed, (
        _("{kernel}. It was updated: restart the computer.") if status.restart_needed else "{kernel}"
    ).format(kernel=status.running_kernel), None
    yield (_("Installed kernels"), bool(status.kernels),
           ", ".join(f"{k.package} {k.release}" for k in status.kernels), None)
    for name in ("qemu-desktop", "qemu-full", "libvirt", "virt-manager", "virtualbox"):
        if name in status.packages:
            yield name, True, status.packages[name], None


class StatusPage(Gtk.Box):
    """The computer, the versions, and where things are. more() gives extra rows on top and may take a second."""

    def __init__(self, more=None):
        self._more, self._extra = more, []
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self._list = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.append(self._list)
        heading = Gtk.Label(xalign=0)
        heading.set_markup("<b>" + GLib.markup_escape_text(_("Where things are")) + "</b>")
        heading.add_css_class("vmt-section")
        self.append(heading)
        grid = Gtk.Grid(column_spacing=18, row_spacing=6)
        places = (
            (_("Disks of virt-manager"), "/var/lib/libvirt/images"),
            (_("Logs of virt-manager's machines"), "/var/log/libvirt/qemu"),
            (_("Machines and logs of VirtualBox"), "~/VirtualBox VMs"),
            (_("What this app added"), str(vmt_status.STATE)),
        )
        for n, (name, path) in enumerate(places):
            grid.attach(vmt_cards.muted(name), 0, n, 1, 1)
            grid.attach(Gtk.Label(label=path, xalign=0, selectable=True, wrap=True), 1, n, 1, 1)
        self.append(grid)
        self.connect("map", lambda _widget: self.refresh())

    def refresh(self):
        """Run the checks off the GTK thread, then redraw."""
        threading.Thread(target=self._look, daemon=True).start()

    def _look(self):
        status = vmt_status.check()
        vmt_cards.to_window(self._show, status, None)
        if self._more:
            vmt_cards.to_window(self._show, status, self._more())

    def _show(self, status, extra):
        # until the new answer is there, the last one stays
        self._extra = self._extra if extra is None else extra
        vmt_cards.clear(self._list)
        for row in (*self._extra, *status_rows(status)):
            self._list.append(vmt_cards.check_row(*row))
        return False
