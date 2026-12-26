# CLAUDE.md

Virtual Machine Tweak Tool (VMT) is a free GTK4 Python app that sets up QEMU + virt-manager or VirtualBox. It ships in nemesis_repo.

- **Entry point:** `usr/share/virtual-machine-tweak-tool/virtual-machine-tweak-tool.py`, started by `usr/bin/virtual-machine-tweak-tool`
- **Modules** are prefixed `vmt_`; `vmt_status.py` stays free of GTK so it is testable.

## Rules that hold

- **Free = setup.** Creating, resetting and deleting virtual machines belongs to the separate, private Virtual Machine Tweak Tool Premium. Never put premium code in this public repo.
- **Hands over to Premium** (same as gaming-tweak-tool): with Premium installed, `usr/bin/virtual-machine-tweak-tool`, and so the menu entry, starts Premium; `--free` opens this app anyway. Both packages install side by side, no conflict.
- **Every Premium page is here greyed out** (`vmt_premium.py`), after the working pages: what it does, its picture (`previews/premium/<page id>.png`, 640 wide, made by
  Premium's `tests/premium-shots.sh` with invented machines) and the button to https://ko-fi.com/s/1ce68b65a9. A new Premium page: add it here and redo
  all pictures in the same round (Erik, 2026-12-26). Words and pictures only.
- **Must work on plain Arch.** firewalld, nemesis_repo and Kiro packages are detected, never required.
- **Root only through `vmt-helper`:** four commands without arguments, package lists inside the helper. One button = one command = one password prompt. A new step prints `vmt-step: <key>` and gets its text in `vmt_plans.STEP_TEXTS`.
- **Remove undoes only what the state file says this app added**, never touches virtual machines or their disks, and refuses while one is running.
- Traps the helper handles, found on real hardware: firewalld does not know the `libvirt` zone until it is reloaded; `virbr0` without a zone; `ip_forward` 0 with the network up; 192.168.122.x already in use inside a virtual machine; an old kernel folder kept on disk.
- `vmt_header.py`, `vmt_info.py`, `vmt_spinner.py`, `vmt_theme.py` and `vmt_i18n.py` come from gaming-tweak-tool: keep them in step.

## Translations

- Every visible string goes through `_()` as a whole sentence with named placeholders; texts in dicts are `N_()`. Never translated: package names, commands, QEMU, virt-manager, VirtualBox, libvirt.
- After changing any visible text: `po/make-mo.sh`, then translate the new entries (0 fuzzy, 0 untranslated). Edit the menu entry in `po/virtual-machine-tweak-tool.desktop.in`, never in `usr/share/applications/`.
