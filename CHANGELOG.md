# Changelog

## 2026.12.26

### First version

- **What Changed:** a new free app that sets up QEMU with virt-manager, or VirtualBox, in one go. It checks the processor, the BIOS switch, kernels, packages,
  services, network and user rights, and says in plain words what is missing. Remove takes away only what the app added.
- **Technical Details:** shared window parts come from gaming-tweak-tool. Root work goes through `vmt-helper`, four commands without arguments, one password
  prompt per button. The helper reloads firewalld when it does not know the `libvirt` zone yet, puts `virbr0` in that zone, turns forwarding on, and picks
  another network range when 192.168.122.x is already in use.
- **Files Modified:** everything (new)
