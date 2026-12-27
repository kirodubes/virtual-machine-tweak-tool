# Virtual Machine Tweak Tool

## 110 SYSTEMS TO TRY WITHOUT TOUCHING YOUR OWN

59 names, such as Debian, Fedora, Ubuntu and Linux Mint, many with a choice of desktop.
That is **Virtual Machine Tweak Tool Premium**: pick a system, it downloads, it is checked, and it runs in a window on your desktop.

**[See the whole list](https://github.com/kirodubes/kiro-discussions/wiki/Linux-ISO-List)** · **[What Premium does](https://github.com/kirodubes/kiro-discussions/wiki/Virtual-Machine-Tweak-Tool)** · **[Get it on Ko-fi](https://ko-fi.com/s/1ce68b65a9)** (minimum donation)

[![Watch the video: 110 systems to try, 10 minutes](https://raw.githubusercontent.com/wiki/kirodubes/kiro-discussions/images/vm/vmt-video.jpg)](https://youtu.be/aoh9olhP29g)

**[Watch the video (10:40)](https://youtu.be/aoh9olhP29g):** pick a system from the list, and see Arch Linux install itself on an eight-year-old computer with 16 GB of memory, which runs two virtual machines at the same time.

## The free app: this repository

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

On Kiro and KiroTux:

```
sudo pacman -Syu virtual-machine-tweak-tool
```

On another Arch system, add the nemesis_repo first: [its page](https://github.com/erikdubois/nemesis_repo#readme) shows how, signature check included. Then install it the
same way.

Start it from your menu, with **Super + Ctrl + Shift + V** on a Kiro desktop, or run `virtual-machine-tweak-tool`.

## License

GPL-3.0, see [LICENSE](LICENSE).

<!-- KIRO-FUNDING-FOOTER:START — managed by Kiro-HQ/cascade-readme-footer.sh -->
## Help fund Kiro

Everything I build here stays free and open — always. If Kiro or any of these
tools have ever saved you time or taught you something, a small monthly
contribution helps keep the work going. Donations target break-even, nothing
more — the core always stays free for everyone.

- GitHub Sponsors: https://github.com/sponsors/erikdubois
- Patreon: https://www.patreon.com/c/kiroproject
- YouTube memberships: https://www.youtube.com/@ErikDubois/join
- Ko-fi: https://ko-fi.com/erikdubois
- PayPal: https://www.paypal.me/erikdubois
<!-- KIRO-FUNDING-FOOTER:END -->
