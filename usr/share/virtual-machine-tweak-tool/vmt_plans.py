"""What each button will do, as text the user reads, plus the one helper command behind it."""

from dataclasses import dataclass

from vmt_i18n import N_, _
from vmt_status import QEMU_PACKAGES

HELPER = "/usr/lib/virtual-machine-tweak-tool/vmt-helper"

# The helper prints "vmt-step: <key>" when it starts a step
STEP_TEXTS = {
    "packages": N_("Updating the system and installing the packages…"),
    "service": N_("Setting the virtual machine service…"),
    "network": N_("Starting the network for your virtual machines…"),
    "group": N_("Setting your user's rights…"),
    "modules": N_("Loading the VirtualBox kernel modules…"),
    "remove": N_("Removing the packages…"),
}


@dataclass
class Plan:
    """The steps as the user reads them, and the command that does them all."""

    steps: list
    argv: list


def _argv(command):
    return ["pkexec", HELPER, command]


def _install_text(packages):
    if packages:
        return _("Update the whole system, then install: {pkgs}").format(pkgs=", ".join(packages))
    return _("Update the whole system")


def setup_qemu(status):
    """Only the steps that still change something, after the system update."""
    steps = [_install_text(status.qemu_missing)]
    if not status.service:
        steps.append(_("Turn on the virtual machine service (libvirt)"))
    if not status.network_ok:
        steps.append(_("Turn on the network for your virtual machines, now and at every start"))
    if "libvirt" not in status.groups_saved:
        steps.append(_("Add your user to the group {group}").format(group="libvirt"))
    return Plan(steps, _argv("setup-qemu"))


def setup_virtualbox(status):
    """VirtualBox, its kernel modules and the headers of every installed kernel."""
    packages = [] if "virtualbox" in status.packages else ["virtualbox"]
    if status.vbox_modules_package is None:
        packages.append("virtualbox-host-dkms")
    steps = [_install_text(packages + status.headers_missing)]
    if "vboxusers" not in status.groups_saved:
        steps.append(_("Add your user to the group {group}").format(group="vboxusers"))
    steps.append(_("Load the VirtualBox kernel modules"))
    return Plan(steps, _argv("setup-virtualbox"))


def _is_vbox(name):
    return name.startswith("virtualbox")


def _is_qemu(name):
    return name in QEMU_PACKAGES or name == "pipewire-jack"


def _remove(packages, group, status, command):
    if not packages:
        return None
    steps = []
    if any(item.startswith(f"group:{group}:") for item in status.state):
        steps.append(_("Take your user out of the group {group}").format(group=group))
    steps.append(_("Remove: {pkgs}").format(pkgs=", ".join(packages)))
    return Plan(steps, _argv(command))


def remove_qemu(status):
    """Undo what this app added, or None when it added nothing."""
    plan = _remove(status.added(_is_qemu), "libvirt", status, "remove-qemu")
    if plan and {"socket", "autostart"} & status.state:
        plan.steps.insert(0, _("Turn off the virtual machine service and its network"))
    return plan


def remove_virtualbox(status):
    """Undo what this app added, or None when it added nothing."""
    return _remove(status.added(_is_vbox), "vboxusers", status, "remove-virtualbox")
