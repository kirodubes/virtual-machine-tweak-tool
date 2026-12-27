"""Plain answers behind the i next to a name: what it is, when you need it, what if you skip it."""

from vmt_i18n import N_

VIRTUALIZATION = (
    N_("A part of your processor that lets it run a second computer inside this one at almost full speed. "
       "Intel calls it VT-x, AMD calls it SVM or AMD-V."),
    N_("Always, for virtual machines."),
    N_("Virtual machines do not start, or are very slow. You turn it on in the BIOS or UEFI settings of your computer."),
)
SERVICE = (
    N_("libvirt, the program in the background that starts and stops your virtual machines."),
    N_("For virt-manager. It only wakes up when you use it."),
    N_("virt-manager says that it cannot connect."),
)
NETWORK = (
    N_("A small private network between this computer and your virtual machines, which also gives them internet."),
    N_("When a virtual machine must reach the internet."),
    N_("New virtual machines have no internet, or do not start."),
)
GROUP = (
    N_("A list of users who may manage virtual machines on this computer."),
    N_("To work without typing your password each time, and in VirtualBox to use USB devices."),
    N_("You are asked for your password more often, and USB devices do not appear in VirtualBox."),
)
MODULES = (
    N_("Small parts that VirtualBox adds to the Linux kernel. They are built on your computer, for each kernel."),
    N_("Always, for VirtualBox."),
    N_("VirtualBox opens, but no virtual machine starts."),
)
HEADERS = (
    N_("The building plans of your kernel. VirtualBox needs them to build its kernel modules."),
    N_("For every kernel you start this computer with."),
    N_("VirtualBox stops working on the kernel without headers."),
)
