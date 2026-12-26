"""The messages VirtualBox shows beside and over a machine: which ones are off. No GTK here. The same in both apps.

VirtualBox keeps a list of names in GUI/SuppressMessages; "all" switches off everything, also the questions before something is
lost. So the app never writes "all": tips go off by default, questions and warnings stay on.
"""

import os
import shutil
import subprocess

import vmt_config

KEY = "GUI/SuppressMessages"
_DONE = "vbox_tips_off"

# group -> names in VirtualBox 7.2
GROUPS = {
    "tips": ("remindAboutAutoCapture", "remindAboutMouseIntegration", "confirmInputCapture", "remindAboutPausedVMInput"),
    "screen": ("confirmGoingFullscreen", "confirmGoingSeamless", "confirmGoingScale", "remindAboutWrongColorDepth",
               "remindAboutGuestAdditionsAreNotActive"),
    "questions": ("confirmPowerOffMachine", "confirmACPIShutdownMachine", "confirmResetMachine", "confirmSettingsDiscarding",
                  "confirmSettingsReloading", "confirmSnapshotRestoring", "confirmStartMultipleMachines"),
    "warnings": ("warnAboutInaccessibleMedia", "warnAboutStateChange", "warnAboutUnaccessibleUSB", "warnAboutWrongUSBMounted",
                 "cannotEnumerateHostUSBDevices"),
}
OFF_BY_DEFAULT = ("tips", "screen")


def _run(*argv):
    done = subprocess.run(["VBoxManage", *argv], capture_output=True, text=True, errors="replace", check=False, timeout=30,
                          stdin=subprocess.DEVNULL, env={**os.environ, "LC_ALL": "C"})
    if done.returncode != 0:
        raise OSError(done.stderr.strip().splitlines()[0] if done.stderr.strip() else "VBoxManage")
    return done.stdout


def _hidden():
    """The names that are off now."""
    out = _run("getextradata", "global", KEY).strip()
    names = out.removeprefix("Value: ").split(",") if out.startswith("Value: ") else []
    return [name.strip() for name in names if name.strip()]


def shown():
    """{group: True when at least one of its messages can still show}. Raises OSError."""
    hidden = _hidden()
    return {group: "all" not in hidden and not set(names) <= set(hidden) for group, names in GROUPS.items()}


def choose(wanted):
    """wanted = {group: show it}; names the app does not know stay as they were. Raises OSError."""
    known = {name for names in GROUPS.values() for name in names} | {"all"}
    hidden = [name for name in _hidden() if name not in known]
    hidden += [name for group, names in GROUPS.items() if not wanted[group] for name in names]
    # without a value VirtualBox forgets the key
    _run("setextradata", "global", KEY, *([",".join(hidden)] if hidden else []))


def tips_off_once():
    """Switch the tips off, one time only and only when the user never chose anything in VirtualBox."""
    if vmt_config.load_prefs().get(_DONE) or not shutil.which("VBoxManage"):
        return
    try:
        if not _hidden():
            choose({group: group not in OFF_BY_DEFAULT for group in GROUPS})
    except (OSError, subprocess.TimeoutExpired):
        # next time then: these are only tips
        return
    vmt_config.update_prefs({_DONE: True})
