# Changelog

## 2026.12.26

### First version

- **What Changed:** a new free app that sets up QEMU with virt-manager, or VirtualBox, in one go. It checks the processor, the BIOS switch, kernels, packages,
  services, network and user rights, and says in plain words what is missing. Remove takes away only what the app added.
- **Technical Details:** shared window parts come from gaming-tweak-tool. Root work goes through `vmt-helper`, four commands without arguments, one password
  prompt per button. The helper reloads firewalld when it does not know the `libvirt` zone yet, puts `virbr0` in that zone, turns forwarding on, and picks
  another network range when 192.168.122.x is already in use. After a restart the libvirt service sleeps until something uses it: the page then says so
  instead of "Off". 13 languages: texts shared with gaming-tweak-tool reused, the rest translated with Copilot and checked.
- **Tested:** on a fresh plain Arch install in a virtual machine, with and without firewalld and with two kernels: set up twice, restart, wrong password,
  Remove refused while a machine runs, Remove (all packages, groups and services back as before, the machine and its disk kept), set up again.
- **Files Modified:** everything (new)

### User rights show OK right after Set up

- **What Changed:** after Set up, "Your user's rights" shows a check mark, with the note to log out and in again. It showed "!" until the next login,
  while the page already said "Ready to use".
- **Technical Details:** `tests/panel_check.py` now also checks that a page refreshes itself after Set up.
- **Files Modified:** `vmt_pages.py`, `tests/panel_check.py`, `CHANGELOG.md`
