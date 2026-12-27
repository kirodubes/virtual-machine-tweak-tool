"""What this computer has for virtual machines: processor, kernels, QEMU + virt-manager, VirtualBox. No GTK here."""

import grp
import os
import pwd
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

MODULES_DIR = Path("/usr/lib/modules")
STATE = Path("/var/lib/virtual-machine-tweak-tool/state")

QEMU_PACKAGES = ("qemu-desktop", "libvirt", "virt-manager", "virt-viewer", "edk2-ovmf", "swtpm", "dnsmasq")
# qemu-full and qemu-base bring the same program
QEMU_PROVIDERS = ("qemu-desktop", "qemu-full", "qemu-base")
# readable by everyone; the network itself is only up once something woke the service
AUTOSTART = Path("/etc/libvirt/qemu/networks/autostart/default.xml")
SOCKETS = ("libvirtd.socket", "libvirtd.service", "virtqemud.socket")


@dataclass
class Kernel:
    """One installed kernel and what VirtualBox needs for it."""

    release: str
    package: str
    vbox_module: bool = False


@dataclass
class Status:
    """One snapshot of the system."""

    cpu_name: str = ""
    cpu_virtualization: bool = False
    inside_vm: bool = False
    kvm: bool = False
    running_kernel: str = ""
    kernels: list = field(default_factory=list)
    packages: dict = field(default_factory=dict)
    service: bool = False
    network: bool = False
    network_waiting: bool = False
    groups_saved: set = field(default_factory=set)
    groups_active: set = field(default_factory=set)
    vbox_loaded: bool = False
    only_nvidia: bool = False
    state: set = field(default_factory=set)

    @property
    def restart_needed(self):
        """True when the running kernel was updated or removed: its modules are gone from disk."""
        return bool(self.kernels) and self.running_kernel not in [k.release for k in self.kernels]

    @property
    def network_ok(self):
        """Up, or set to come up as soon as the sleeping service is used."""
        return self.network or self.network_waiting

    @property
    def qemu_missing(self):
        """Packages of the QEMU set that are not installed."""
        missing = [p for p in QEMU_PACKAGES[1:] if p not in self.packages]
        if not any(p in self.packages for p in QEMU_PROVIDERS):
            missing.insert(0, QEMU_PACKAGES[0])
        return missing

    @property
    def qemu_ready(self):
        """Everything set up; the group may still wait for the next login."""
        return not self.qemu_missing and self.service and self.network_ok and "libvirt" in self.groups_saved

    @property
    def vbox_modules_package(self):
        """The package that brings VirtualBox's kernel modules, or None."""
        return next((p for p in sorted(self.packages) if p.startswith("virtualbox-host-")), None)

    @property
    def headers_missing(self):
        """Header packages missing for an installed kernel; only modules built with dkms need them."""
        if self.vbox_modules_package not in (None, "virtualbox-host-dkms"):
            return []
        wanted = {f"{k.package}-headers" for k in self.kernels}
        return sorted(p for p in wanted if p not in self.packages)

    @property
    def vbox_ready(self):
        """Installed, module loaded and in the group."""
        return ("virtualbox" in self.packages and self.vbox_modules_package is not None and self.vbox_loaded
                and not self.headers_missing and "vboxusers" in self.groups_saved)

    def added(self, names):
        """The packages of names (a tuple, or a test for a name) that this app installed."""
        test = names if callable(names) else names.__contains__
        return sorted(item[4:] for item in self.state if item.startswith("pkg:") and test(item[4:]))


def cpu_flags(cpuinfo_text):
    """The flags of the first processor in /proc/cpuinfo."""
    m = re.search(r"^flags\s*:\s*(.*)$", cpuinfo_text, re.M)
    return set(m.group(1).split()) if m else set()


def cpu_name(cpuinfo_text):
    """The name of the processor as its maker writes it, or an empty text."""
    match = re.search(r"^model name\s*:\s*(.+)$", cpuinfo_text, re.M)
    return " ".join(match.group(1).split()) if match else ""


def parse_packages(pacman_q_text):
    """`pacman -Q` output as {name: version}."""
    return dict(line.split(" ", 1) for line in pacman_q_text.splitlines() if " " in line)


def find_kernels(modules_dir=MODULES_DIR):
    """Every installed kernel; a folder without vmlinuz is a leftover of a removed one."""
    kernels = []
    for base in sorted(modules_dir.glob("*/pkgbase")):
        folder = base.parent
        if (folder / "vmlinuz").exists():
            kernels.append(Kernel(folder.name, base.read_text().strip(), any(folder.glob("**/vboxdrv.ko*"))))
    return kernels


def network_active(virbr_dir=Path("/sys/class/net/virbr0")):
    """True when the network for virtual machines is up; read here because asking libvirt can want a password."""
    return virbr_dir.exists()


def read_state(path=STATE):
    """What this app itself changed, one item per line."""
    try:
        return set(path.read_text().split("\n")) - {""}
    except OSError:
        return set()


def _run(*argv):
    try:
        return subprocess.run(argv, capture_output=True, text=True, check=False).stdout
    except FileNotFoundError:
        return ""


def only_nvidia(folder=Path("/sys/class/drm")):
    """True when every graphics card is NVIDIA's: QEMU's 3D does not start on its driver."""
    vendors = {_read(node / "device/vendor").strip() for node in folder.glob("render*")} - {""}
    return vendors == {"0x10de"}


def _read(path):
    try:
        return Path(path).read_text()
    except OSError:
        return ""


def _saved_groups():
    user = pwd.getpwuid(os.getuid()).pw_name
    return {g.gr_name for g in grp.getgrall() if user in g.gr_mem}


def active_groups():
    """The groups that count in this session."""
    names = set()
    for gid in os.getgroups():
        try:
            names.add(grp.getgrgid(gid).gr_name)
        except KeyError:
            pass
    return names


def check():
    """Build a Status from this system."""
    awake = "active" in _run("systemctl", "is-active", "libvirtd.service", "virtnetworkd.service").split()
    flags = cpu_flags(_read("/proc/cpuinfo"))
    enabled = _run("systemctl", "is-enabled", *SOCKETS).split()
    return Status(
        cpu_name=cpu_name(_read("/proc/cpuinfo")),
        cpu_virtualization=bool(flags & {"vmx", "svm"}),
        inside_vm="hypervisor" in flags,
        kvm=os.path.exists("/dev/kvm"),
        running_kernel=os.uname().release,
        kernels=find_kernels(),
        packages=parse_packages(_run("pacman", "-Q")),
        service="enabled" in enabled,
        network=network_active(),
        network_waiting=not awake and AUTOSTART.is_symlink(),
        groups_saved=_saved_groups(),
        groups_active=active_groups(),
        vbox_loaded=re.search(r"^vboxdrv ", _read("/proc/modules"), re.M) is not None,
        only_nvidia=only_nvidia(),
        state=read_state(),
    )
