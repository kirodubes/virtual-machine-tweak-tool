"""Tests for the checks, the plans and the root helper's own rules; nothing here changes the system."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "usr/share/virtual-machine-tweak-tool"))

import vmt_plans as pl  # noqa: E402
import vmt_status as st  # noqa: E402

HELPER = ROOT / "usr/lib/virtual-machine-tweak-tool/vmt-helper"
ALL_QEMU = dict.fromkeys(st.QEMU_PACKAGES, "1")


def _helper(code, state="", modules=()):
    """Run bash code with the helper's functions loaded, on a temporary state file and modules folder."""
    with tempfile.TemporaryDirectory() as tmp:
        for release, package, kernel in modules:
            folder = Path(tmp, "modules", release)
            folder.mkdir(parents=True)
            (folder / "pkgbase").write_text(package + "\n")
            if kernel:
                (folder / "vmlinuz").touch()
        Path(tmp, "state").write_text(state)
        source = HELPER.read_text().rsplit('main "$@"', 1)[0]
        script = f'{source}\nSTATE_DIR={tmp}; STATE_FILE={tmp}/state; MODULES_DIR={tmp}/modules\n{code}\n'
        Path(tmp, "run.sh").write_text(script)
        out = subprocess.run(["bash", f"{tmp}/run.sh"], capture_output=True, text=True, check=False,
                             env={"PATH": os.environ["PATH"]})
        return out.returncode, out.stdout, Path(tmp, "state").read_text()


class StatusTests(unittest.TestCase):
    def test_cpu_flags(self):
        self.assertIn("vmx", st.cpu_flags("processor\t: 0\nflags\t\t: fpu vmx sse\nbugs\t: x\n"))
        self.assertEqual(st.cpu_flags(""), set())

    def test_kernels_skip_leftovers(self):
        with tempfile.TemporaryDirectory() as tmp:
            for release, kernel in (("7.1-arch1", False), ("7.3-arch1", True)):
                Path(tmp, release).mkdir()
                Path(tmp, release, "pkgbase").write_text("linux\n")
                if kernel:
                    Path(tmp, release, "vmlinuz").touch()
            Path(tmp, "7.3-arch1", "updates", "dkms").mkdir(parents=True)
            Path(tmp, "7.3-arch1", "updates", "dkms", "vboxdrv.ko.zst").touch()
            self.assertEqual(st.find_kernels(Path(tmp)), [st.Kernel("7.3-arch1", "linux", True)])

    def test_headers_go_by_package(self):
        kernels = [st.Kernel("7.2-arch1", "linux"), st.Kernel("7.3-arch1", "linux"), st.Kernel("6.18-lts", "linux-lts")]
        self.assertEqual(st.Status(kernels=kernels, packages={"linux-headers": "7.3"}).headers_missing,
                         ["linux-lts-headers"])
        ready_made = {"virtualbox-host-modules-arch": "7"}
        self.assertEqual(st.Status(kernels=kernels, packages=ready_made).headers_missing, [])

    def test_qemu_full_counts_as_qemu(self):
        packages = {k: v for k, v in ALL_QEMU.items() if k != "qemu-desktop"} | {"qemu-full": "1"}
        self.assertEqual(st.Status(packages=packages).qemu_missing, [])

    def test_restart_needed(self):
        kernels = [st.Kernel("7.3-arch1", "linux")]
        self.assertTrue(st.Status(kernels=kernels, running_kernel="7.2-arch1").restart_needed)
        self.assertFalse(st.Status(kernels=kernels, running_kernel="7.3-arch1").restart_needed)

    def test_ready_needs_everything(self):
        ready = st.Status(packages=ALL_QEMU, service=True, network=True, groups_saved={"libvirt"})
        self.assertTrue(ready.qemu_ready)
        for change in ({"service": False}, {"network": False}, {"groups_saved": set()}, {"packages": {}}):
            self.assertFalse(st.Status(**{**ready.__dict__, **change}).qemu_ready)

    def test_sleeping_service_after_a_restart_is_ready(self):
        asleep = st.Status(packages=ALL_QEMU, service=True, network_waiting=True, groups_saved={"libvirt"})
        self.assertTrue(asleep.qemu_ready)


class PlanTests(unittest.TestCase):
    def test_setup_lists_only_what_is_missing(self):
        self.assertEqual(len(pl.setup_qemu(st.Status()).steps), 4)
        done = st.Status(packages=ALL_QEMU, service=True, network=True, groups_saved={"libvirt"})
        self.assertEqual(len(pl.setup_qemu(done).steps), 1)

    def test_one_command_without_arguments(self):
        for plan in (pl.setup_qemu(st.Status()), pl.setup_virtualbox(st.Status())):
            self.assertEqual(plan.argv[:2], ["pkexec", pl.HELPER])
            self.assertEqual(len(plan.argv), 3)

    def test_remove_leaves_what_was_there_before(self):
        status = st.Status(packages=ALL_QEMU | {"virtualbox": "7"})
        self.assertIsNone(pl.remove_qemu(status))
        self.assertIsNone(pl.remove_virtualbox(status))

    def test_remove_keeps_the_two_apart(self):
        status = st.Status(state={"pkg:virt-manager", "pkg:virtualbox", "group:vboxusers:me", "socket"})
        self.assertNotIn("virtualbox", " ".join(pl.remove_qemu(status).steps))
        self.assertNotIn("virt-manager", " ".join(pl.remove_virtualbox(status).steps))

    def test_every_helper_step_has_a_text(self):
        used = {line.split("step ", 1)[1].split(";")[0].split()[0] for line in HELPER.read_text().splitlines()
                if line.startswith("    step ")}
        self.assertEqual(used, set(pl.STEP_TEXTS))


class LanguageTests(unittest.TestCase):
    def test_every_language_has_everything(self):
        languages = (ROOT / "po/LINGUAS").read_text().split()
        self.assertEqual(len(languages), 13)
        policy = next((ROOT / "usr/share/polkit-1/actions").iterdir()).read_text()
        desktop = (ROOT / "usr/share/applications/virtual-machine-tweak-tool.desktop").read_text()
        for language in languages:
            self.assertIn(f'<message xml:lang="{language}">', policy)
            self.assertIn(f"\nComment[{language}]=", desktop)
            self.assertTrue((ROOT / f"usr/share/locale/{language}/LC_MESSAGES/virtual-machine-tweak-tool.mo").exists())
            stats = subprocess.run(["msgfmt", "--statistics", "-o", "/dev/null", ROOT / f"po/{language}.po"],
                                   capture_output=True, text=True, check=False, env={**os.environ, "LC_ALL": "C"}).stderr
            self.assertNotRegex(stats, "fuzzy|untranslated")


class HelperTests(unittest.TestCase):
    def test_package_lists_match_the_app(self):
        _code, out, _state = _helper('printf "%s\\n" "${QEMU_PKGS[@]}"')
        self.assertEqual(set(out.split()), set(st.QEMU_PACKAGES) | {"pipewire-jack"})

    def test_refuses_unknown_and_extra(self):
        for argv in ([], ["install"], ["setup-qemu", "evil"], ["setup-qemu"]):
            self.assertEqual(subprocess.run([HELPER, *argv], capture_output=True, check=False).returncode, 2)

    def test_headers_for_real_kernels_only(self):
        modules = (("7.2", "linux", False), ("7.3", "linux-cachyos", True), ("6.18", "linux-lts", True))
        self.assertEqual(_helper("kernel_headers", modules=modules)[1].split(),
                         ["linux-cachyos-headers", "linux-lts-headers"])

    def test_state_is_written_once_and_cleaned(self):
        code, _out, state = _helper("state_add pkg:a; state_add pkg:a; state_add socket; state_del pkg:a")
        self.assertEqual((code, state), (0, "socket\n"))

    def test_install_records_only_new_packages(self):
        stub = ('pacman() { if [[ "$1" == -Syu ]]; then touch "$STATE_DIR/done"; elif [[ -e "$STATE_DIR/done" ]]; '
                'then printf "lib\\nnew\\nold\\n"; else echo old; fi; }\ninstall_pkgs old new')
        self.assertEqual(_helper(stub)[2], "pkg:new\ndep:lib\n")

    def test_remove_protects_older_dependencies(self):
        stub = ('pacman() { case "$1" in -Rsp) printf "virtualbox\\nlib\\ndkms\\n";; -Qq) [[ "$2" != lib ]];; '
                '*) echo "RUN $*";; esac; }\nremove_added virtualbox')
        code, out, state = _helper(stub, state="pkg:virtualbox\ndep:lib\n")
        self.assertEqual((code, state), (0, ""))
        runs = [line for line in out.splitlines() if line.startswith("RUN")]
        self.assertEqual(runs, ["RUN -Dq --asexplicit dkms", "RUN -Rs --noconfirm virtualbox", "RUN -Dq --asdeps dkms"])

    def test_remove_touches_only_recorded_packages(self):
        stub = 'pacman() { [[ "$1" == -Rs ]] && echo "RS $*"; return 0; }\nremove_added libvirt dnsmasq'
        code, out, state = _helper(stub, state="pkg:libvirt\n")
        self.assertEqual((code, state), (0, ""))
        self.assertIn("RS -Rs --noconfirm libvirt\n", out)

    def test_remove_keeps_a_package_something_needs(self):
        stub = ('pacman() { if [[ "$1" == -Rs ]]; then [[ "$*" != *dnsmasq* ]]; fi; }\n'
                'remove_added libvirt dnsmasq')
        code, _out, state = _helper(stub, state="pkg:libvirt\npkg:dnsmasq\n")
        self.assertEqual((code, state), (0, "pkg:dnsmasq\n"))

    def test_other_network_range_when_taken(self):
        self.assertEqual(_helper('ip() { [[ "$*" != *.122.0* ]] || echo used; }\nfree_subnet')[1], "123\n")

    def test_remove_refuses_while_a_machine_runs(self):
        code, out, state = _helper("pgrep() { echo 1; }\nremove_qemu", state="pkg:libvirt\n")
        self.assertEqual((code, state), (4, "pkg:libvirt\n"))
        self.assertIn("vmt-stop: running", out)


if __name__ == "__main__":
    unittest.main()
