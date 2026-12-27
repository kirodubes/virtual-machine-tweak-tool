# Changelog

## 2026.12.27

### The page about ISO files starts with 110 systems

- **What Changed:** the greyed page about ISO files opens with "110 systems to try without touching your own", the 59 names behind them, and a button to the whole list on the wiki. New picture of the Download tab.
- **Technical Details:** `SYSTEMS, NAMES` in `vmt_premium.py`; a test in Premium compares them with its own list. New `HELP_ISOS` in `vmt_header.py`. 13 languages.
- **Tested:** the page in English and German on a virtual screen, the button opens the list; 28 tests.
- **Files Modified:** `vmt_premium.py`, `vmt_header.py`, `previews/premium/new-2.png`, `po/`, `usr/share/locale/`

### README: 110 systems to try

- **What Changed:** the README starts with what Virtual Machine Tweak Tool Premium gives you, 110 systems to try without touching your own, with the list, the wiki and Ko-fi. The free app follows under its own heading.
- **Video:** KIRO 259 as a large picture that opens YouTube; the picture is on the wiki.
- **Technical Details:** 110 counts the ISO files to choose, 59 the names behind them.
- **Files Modified:** `README.md`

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

### The page no longer lags behind on a busy computer

- **What Changed:** after a step, or after closing the password window, the page could keep showing "Waiting for your password" for seconds. It now
  follows at once. Long lines in Details wrap instead of running out of sight.
- **Technical Details:** found on picard. `GLib.idle_add` runs after drawing, and the turning spinner draws all the time: with every processor thread busy
  a message waited up to 6.4 s. `vmt_cards.to_window` sends them with normal priority: 0.00 s in the same test.
- **Files Modified:** `vmt_cards.py`, `vmt_pages.py`, `CHANGELOG.md`

### Not QEMU and VirtualBox at the same time

- **What Changed:** with both installed, both pages say to run machines in one of them at a time. Details shows the steps as normal text.
- **Technical Details:** on picard (kernel 7.4) a QEMU machine stopped with "KVM: entry failed, hardware error" while a VirtualBox machine started, once
  in eleven tries.
- **Tested on picard (Kiro XFCE, French):** both set up through the window and the password prompt, on linux-cachyos and linux-lts. Start-up: window after
  0.3 s (0.6 s cold), checks after 0.4 s.
- **Files Modified:** `vmt_pages.py`, `vmt_cards.py`, `po/`, `CHANGELOG.md`

### Remove no longer takes older dependencies along

- **What Changed:** Remove could also take away a package that was there before the app, when it was marked as a dependency nobody needs: on Kiro that
  was `dkms`. The app now records which dependencies came along with Set up and removes only those.
- **Technical Details:** `vmt-helper` writes `dep:` lines in the state file; before `pacman -Rs` it marks older ones as explicitly installed, and back after it.
- **Tested on picard:** both set up and removed: every package, its install reason and the groups as before.
- **Files Modified:** `vmt-helper`, `tests/test_vmt.py`, `CHANGELOG.md`

### The password window speaks your language

- **What Changed:** the text of the password window is translated in the 13 languages, like the rest of the app (14 with English).
- **Technical Details:** the sentence comes from our premium apps. A test now checks that every language has the app, the menu entry and this window.
- **Files Modified:** `be.kiroproject.virtual-machine-tweak-tool.policy`, `tests/test_vmt.py`, `CHANGELOG.md`

### Hands over to Premium

- **What Changed:** with Virtual Machine Tweak Tool Premium installed, the command and the menu entry open Premium; `--free` opens this app.
- **Technical Details:** the same way as gaming-tweak-tool. `vmt_status.active_groups` is public now, Premium uses it.
- **Files Modified:** `usr/bin/virtual-machine-tweak-tool`, `vmt_status.py`, `CLAUDE.md`, `CHANGELOG.md`

### Shows what Premium adds

- **What Changed:** two new pages below the working ones, greyed out: Maintenance and Leftovers of Virtual Machine Tweak Tool Premium, with what they do, pictures
  and a button to Ko-fi.
- **Technical Details:** `vmt_premium.py`, words and pictures only; the pictures show invented machines. Same way as gaming-tweak-tool.
- **Files Modified:** `vmt_premium.py` (new), `vmt_shell.py`, `vmt.css`, `previews/premium/*` (new), `po/`, `usr/share/locale/`, `CLAUDE.md`, `CHANGELOG.md`

### New pictures of the Premium pages

- **What Changed:** the pictures show the new menu order of Premium: Maintenance and Leftovers come after VirtualBox.
- **Files Modified:** `previews/premium/*`, `CHANGELOG.md`

### The new Premium page ISOs

- **What Changed:** one more greyed page: ISOs of Virtual Machine Tweak Tool Premium, with its picture. All pictures show Premium's new menu.
- **Files Modified:** `vmt_premium.py`, `vmt_shell.py`, `previews/premium/*`, `po/`, `usr/share/locale/`, `CHANGELOG.md`

### Premium page Profiles, greyed

- **What Changed:** the menu shows the new Premium page Profiles (a machine that installs itself), with its picture; the pictures renewed for the new menu.
- **Files Modified:** `vmt_shell.py`, `vmt_premium.py`, `previews/premium/`, `po/`

### VirtualBox: no tips over the machine

- **What Changed:** once VirtualBox is ready, its tips (mouse integration, keyboard capture, full screen) are switched off, one time only. Questions before something is lost and
  warnings stay on, and a choice the user made in VirtualBox itself is left alone. Help > Reset All Warnings in VirtualBox brings the tips back.
- **Files Modified:** `vmt_vbox_messages.py`, `tests/test_vbox_messages.py` (new), `vmt_pages.py`, `vmt_premium.py`, `previews/premium/`, `po/`

### Premium page Machines, greyed

- **What Changed:** the menu shows the new Premium page Machines, with its picture; all Premium pictures renewed for the new menu.
- **Files Modified:** `vmt_shell.py`, `vmt_premium.py`, `previews/premium/`, `po/`

### Premium pages: new pictures and texts

- **What Changed:** the greyed pages show what Premium 26.12-05 adds: downloads with a green light, Shut down, icons in the lists.
- **Files Modified:** `vmt_premium.py`, `previews/premium/`, `po/`

## 2026.12.27

### Set up on one page, and which program to choose

- **What Changed:** QEMU + virt-manager and VirtualBox are two tabs of one page, Set up, with a line that says which one suits this computer. The greyed Premium pages follow Premium's new
  menu: Machines, New machine, Clean up, with new pictures.
- **Technical Details:** `vmt_tabs.py` builds a tab when it is first opened; the first tab is the program that is installed. NVIDIA-only computers are told that desktops that need 3D can
  stay black in QEMU. `--page` still takes the old names.
- **Files Modified:** `vmt_tabs.py` (new), `vmt_shell.py`, `vmt_pages.py`, `vmt_status.py`, `vmt_premium.py`, `previews/premium/`, `po/`, `usr/share/locale/`, `CHANGELOG.md`

### Status names the processor; new Premium pictures

- **What Changed:** Status shows the processor, and that ISO files for ARM do not work on it. The greyed Premium pages show Premium's newest pages: choosing a system to download, sorting,
  the totals.
- **Files Modified:** `vmt_status.py`, `vmt_pages.py`, `vmt_premium.py`, `previews/premium/`, `po/`, `usr/share/locale/`, `CHANGELOG.md`

### New picture of the Premium page Profiles

- **What Changed:** a profile no longer names Arch Linux in Premium; the picture shows it.
- **Files Modified:** `previews/premium/new-3.png`, `CHANGELOG.md`

### Premium page ISO files

- **What Changed:** the greyed page New machine is called ISO files and Profiles has its own page, as in Premium; all Premium pictures renewed.
- **Files Modified:** `vmt_shell.py`, `previews/premium/`, `po/`, `usr/share/locale/`, `CHANGELOG.md`

### VirtualBox: all its messages off by default

- **What Changed:** besides the tips, the questions and the warnings of VirtualBox are now off by default too (Erik). It happens once, and only when the user never chose anything in VirtualBox.
  In VirtualBox, Help, Reset All Warnings brings them back.
- **Technical Details:** the known names are written, never "all": a message that a later VirtualBox brings still shows. `tips_off_once` is now `off_once`.
- **Files Modified:** `vmt_vbox_messages.py`, `vmt_pages.py`, `tests/`

### New pictures of the Premium pages

- **What Changed:** all pictures of Premium are new, and its pages Machines and Profiles name what it gained: going back to an earlier moment, copies, more memory or disk, a shared folder, and which
  systems install themselves.
- **Files Modified:** `vmt_premium.py`, `previews/premium/`, `po/`

### Help, and how to turn on virtualization

- **What Changed:** a Help button in the top bar opens the app's page on the KiroTux wiki. When virtualization is off, Show how beside that check opens a page that explains how to turn it on in the
  BIOS, with Erik's videos (Erik: many users struggle with that setting).
- **BIOS or UEFI:** the check now says "Turn it on in the BIOS or UEFI settings", as the wiki page does (Erik), in every language. The text behind the small i too.
- **Technical Details:** the addresses are `HELP` and `HELP_BIOS` in `vmt_header.py`; `check_row()` takes an optional button. 3 new texts, translated with Copilot and checked. Top bar measured in 14
  languages: only Premium in Russian needs more than 900 (923), so its window opens a little wider.
- **Files Modified:** `vmt_header.py`, `vmt_cards.py`, `vmt_pages.py`, `po/`, `previews/premium/` (new pictures)
