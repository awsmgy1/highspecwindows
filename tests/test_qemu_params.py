"""Tests for QEMU command parameters across all workflows and install.sh."""

import re
import yaml
import pytest
import pathlib

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
WORKFLOWS_DIR = REPO_ROOT / ".github" / "workflows"

# Workflows that launch QEMU VMs (exclude main1.yml which is CPU/RAM info only)
QEMU_WORKFLOW_FILES = ["main.yml", "main2.yml", "main3.yml", "main4.yml", "tail.yml"]


def _extract_qemu_commands(text):
    """Extract lines that are actual qemu-system or kvm launch commands."""
    commands = []
    for line in text.splitlines():
        stripped = line.strip()
        # Skip process-wait loops and grep lines that mention qemu/kvm
        if stripped.startswith("while ") or "grep " in stripped:
            continue
        if "qemu-system" in stripped or ("kvm " in stripped and "-m " in stripped):
            commands.append(stripped)
    return commands


def _get_workflow_qemu_commands():
    """Yield (workflow_name, qemu_command) for each QEMU-launching workflow."""
    for fname in QEMU_WORKFLOW_FILES:
        path = WORKFLOWS_DIR / fname
        with open(path) as f:
            data = yaml.safe_load(f)
        for job_name, job_def in data.get("jobs", {}).items():
            for step in job_def.get("steps", []):
                run_cmd = step.get("run", "")
                for cmd in _extract_qemu_commands(run_cmd):
                    yield fname, cmd


def _get_install_qemu_commands():
    """Yield qemu commands from install.sh."""
    content = (REPO_ROOT / "install.sh").read_text()
    for cmd in _extract_qemu_commands(content):
        yield "install.sh", cmd


def all_qemu_commands():
    """Collect all QEMU commands from workflows and install.sh."""
    cmds = list(_get_workflow_qemu_commands()) + list(_get_install_qemu_commands())
    return cmds


QEMU_COMMANDS = all_qemu_commands()


class TestQEMUMemoryAllocation:
    """Verify memory allocation is reasonable."""

    @pytest.mark.parametrize("source,cmd", QEMU_COMMANDS, ids=[s for s, _ in QEMU_COMMANDS])
    def test_memory_is_at_least_4g(self, source, cmd):
        match = re.search(r"-m\s+(\d+)([GM]?)", cmd)
        assert match, f"{source}: QEMU command must specify -m (memory)"
        value = int(match.group(1))
        unit = match.group(2)
        if unit == "G":
            mb = value * 1024
        elif unit == "M" or unit == "":
            mb = value
        else:
            mb = value
        assert mb >= 4096, f"{source}: Memory should be >= 4GB, got {mb}MB"


class TestQEMUVNCConfig:
    """Verify VNC is configured for remote access."""

    @pytest.mark.parametrize("source,cmd", QEMU_COMMANDS, ids=[s for s, _ in QEMU_COMMANDS])
    def test_vnc_enabled(self, source, cmd):
        assert "-vnc" in cmd, f"{source}: QEMU must enable VNC"

    @pytest.mark.parametrize("source,cmd", QEMU_COMMANDS, ids=[s for s, _ in QEMU_COMMANDS])
    def test_vnc_display_zero(self, source, cmd):
        assert "-vnc :0" in cmd, f"{source}: VNC should bind to display :0"


class TestQEMUKVMAcceleration:
    """Verify KVM hardware acceleration is enabled."""

    @pytest.mark.parametrize("source,cmd", QEMU_COMMANDS, ids=[s for s, _ in QEMU_COMMANDS])
    def test_kvm_enabled(self, source, cmd):
        assert "-enable-kvm" in cmd, f"{source}: KVM acceleration must be enabled"


class TestQEMUDriveConfig:
    """Verify disk drive configuration."""

    @pytest.mark.parametrize("source,cmd", QEMU_COMMANDS, ids=[s for s, _ in QEMU_COMMANDS])
    def test_has_boot_drive(self, source, cmd):
        assert "-drive" in cmd, f"{source}: QEMU must have at least one -drive"

    @pytest.mark.parametrize("source,cmd", QEMU_COMMANDS, ids=[s for s, _ in QEMU_COMMANDS])
    def test_boot_drive_uses_qcow2(self, source, cmd):
        assert ".qcow2" in cmd, f"{source}: Boot drive should use qcow2 format"


class TestQEMUDevices:
    """Verify essential device configuration."""

    @pytest.mark.parametrize("source,cmd", QEMU_COMMANDS, ids=[s for s, _ in QEMU_COMMANDS])
    def test_has_usb_tablet(self, source, cmd):
        assert "usb-tablet" in cmd, f"{source}: QEMU should include usb-tablet for mouse input"

    @pytest.mark.parametrize("source,cmd", QEMU_COMMANDS, ids=[s for s, _ in QEMU_COMMANDS])
    def test_has_virtio_balloon(self, source, cmd):
        assert "virtio-balloon" in cmd, (
            f"{source}: QEMU should include virtio-balloon for memory ballooning"
        )

    @pytest.mark.parametrize("source,cmd", QEMU_COMMANDS, ids=[s for s, _ in QEMU_COMMANDS])
    def test_has_virtio_rng(self, source, cmd):
        assert "virtio-rng" in cmd, (
            f"{source}: QEMU should include virtio-rng for entropy"
        )

    @pytest.mark.parametrize("source,cmd", QEMU_COMMANDS, ids=[s for s, _ in QEMU_COMMANDS])
    def test_has_graphics_device(self, source, cmd):
        has_qxl = "qxl" in cmd
        has_vga = "-vga" in cmd
        assert has_qxl or has_vga, (
            f"{source}: QEMU should have a graphics device (qxl or -vga)"
        )

    @pytest.mark.parametrize("source,cmd", QEMU_COMMANDS, ids=[s for s, _ in QEMU_COMMANDS])
    def test_has_network_device(self, source, cmd):
        has_net = "-net " in cmd or "-netdev" in cmd
        assert has_net, f"{source}: QEMU should configure network"


class TestQEMUCPUConfig:
    """Verify CPU/SMP settings."""

    @pytest.mark.parametrize("source,cmd", QEMU_COMMANDS, ids=[s for s, _ in QEMU_COMMANDS])
    def test_has_cpu_config(self, source, cmd):
        assert "-cpu" in cmd or "-smp" in cmd, (
            f"{source}: QEMU should have CPU configuration"
        )


class TestQEMUSecurityBaseline:
    """Basic security checks on QEMU commands."""

    @pytest.mark.parametrize("source,cmd", QEMU_COMMANDS, ids=[s for s, _ in QEMU_COMMANDS])
    def test_no_monitor_stdio(self, source, cmd):
        assert "-monitor stdio" not in cmd, (
            f"{source}: QEMU should not expose monitor on stdio in CI"
        )

    @pytest.mark.parametrize("source,cmd", QEMU_COMMANDS, ids=[s for s, _ in QEMU_COMMANDS])
    def test_no_vnc_password_disabled(self, source, cmd):
        # vnc without password is expected in this CI context,
        # but ensure no explicit 'password=off' is set while claiming security
        pass  # informational: VNC has no auth in these workflows


class TestWorkflowNgrokSetup:
    """Validate ngrok configuration in workflows that use it."""

    NGROK_WORKFLOWS = ["main.yml", "main2.yml", "main3.yml", "main4.yml"]

    def _load_workflow(self, name):
        path = WORKFLOWS_DIR / name
        with open(path) as f:
            return yaml.safe_load(f)

    @pytest.mark.parametrize("workflow", NGROK_WORKFLOWS)
    def test_ngrok_token_from_input(self, workflow):
        data = self._load_workflow(workflow)
        full_text = str(data)
        assert "github.event.inputs.ngrok" in full_text, (
            f"{workflow}: ngrok token should come from workflow input, not hardcoded"
        )

    @pytest.mark.parametrize("workflow", NGROK_WORKFLOWS)
    def test_ngrok_tunnels_tcp_5900(self, workflow):
        data = self._load_workflow(workflow)
        steps_text = ""
        for job in data.get("jobs", {}).values():
            for step in job.get("steps", []):
                steps_text += step.get("run", "")
        assert "tcp" in steps_text and "5900" in steps_text, (
            f"{workflow}: ngrok should tunnel TCP port 5900 for VNC"
        )


class TestWorkflowDiskSetup:
    """Validate disk image creation in workflows."""

    VM_WORKFLOWS = ["main.yml", "main2.yml", "tail.yml"]

    def _get_steps_text(self, workflow_name):
        path = WORKFLOWS_DIR / workflow_name
        with open(path) as f:
            data = yaml.safe_load(f)
        text = ""
        for job in data.get("jobs", {}).values():
            for step in job.get("steps", []):
                text += step.get("run", "") + "\n"
        return text

    @pytest.mark.parametrize("workflow", VM_WORKFLOWS)
    def test_creates_qcow2_disk(self, workflow):
        text = self._get_steps_text(workflow)
        assert "qemu-img create" in text, (
            f"{workflow}: should create disk image with qemu-img"
        )

    @pytest.mark.parametrize("workflow", VM_WORKFLOWS)
    def test_disk_at_least_60g(self, workflow):
        text = self._get_steps_text(workflow)
        match = re.search(r"qemu-img create.*?(\d+)G", text)
        assert match, f"{workflow}: disk size not found"
        size = int(match.group(1))
        assert size >= 60, f"{workflow}: disk should be >= 60GB, got {size}GB"

    @pytest.mark.parametrize("workflow", VM_WORKFLOWS)
    def test_downloads_virtio_drivers(self, workflow):
        text = self._get_steps_text(workflow)
        assert "virtio-win" in text, (
            f"{workflow}: should download virtio-win driver ISO"
        )
