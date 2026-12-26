# Virtual Machine Tweak Tool

Virtual Machine Tweak Tool sets up virtual machines on Arch Linux: QEMU with virt-manager, or VirtualBox. It checks what is there, tells you in plain words what is missing, and sets it up with one click and one password.

It is built for Kiro and also works on plain Arch Linux. It needs nothing from Kiro's own repositories.

## What it does

- **QEMU + virt-manager:** installs the packages, turns on the libvirt service, starts the network for your virtual machines and gives your user the right to manage them. With firewalld running, it also takes care of the firewall zone.
- **VirtualBox:** installs VirtualBox, its kernel modules and the headers for every kernel on your computer, loads the modules and gives your user the rights for USB devices.
- **Checks:** virtualization in the processor and the BIOS, kernels, packages, services, network and user rights.
- **Remove:** takes away only what this app added. Your virtual machines and their disks stay.
- **Plain explanations:** a small i next to a technical name tells you what it is, when you need it and what happens if you skip it.
- **13 languages** besides English.

The app runs as your normal user. It asks for your password only when it changes the system.

## What it ships

| Path | What |
|---|---|
| `/usr/bin/virtual-machine-tweak-tool` | Launcher |
| `/usr/share/virtual-machine-tweak-tool/` | The app (Python, GTK4) |
| `/usr/lib/virtual-machine-tweak-tool/vmt-helper` | Root helper (pkexec) with four fixed commands |
| `/usr/share/polkit-1/actions/be.kiroproject.virtual-machine-tweak-tool.policy` | Password prompt for the helper |

## Install

On Kiro:

```
sudo pacman -S virtual-machine-tweak-tool
```

## License

GPL-3.0, see [LICENSE](LICENSE).
