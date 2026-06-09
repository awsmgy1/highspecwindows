"""Tests for workflow input parameters and configuration specifics."""

import yaml
import pytest
import pathlib

WORKFLOWS_DIR = pathlib.Path(__file__).resolve().parent.parent / ".github" / "workflows"


def load_workflow(name):
    with open(WORKFLOWS_DIR / name) as f:
        return yaml.safe_load(f)


def get_trigger(data):
    """Get the 'on' trigger config — PyYAML parses bare `on` as boolean True."""
    if "on" in data:
        return data["on"]
    if True in data:
        return data[True]
    return {}


def _get_full_text(data):
    """Return string repr of entire workflow for searching."""
    return str(data)


class TestMainWorkflowInputs:
    """Validate main.yml workflow inputs."""

    def test_ngrok_token_from_secrets(self):
        data = load_workflow("main.yml")
        full_text = _get_full_text(data)
        assert "secrets.NGROK_AUTH_TOKEN" in full_text, (
            "main.yml should use secrets.NGROK_AUTH_TOKEN, not a plaintext input"
        )

    def test_requires_iso_link(self):
        data = load_workflow("main.yml")
        inputs = get_trigger(data)["workflow_dispatch"].get("inputs", {})
        assert "link_iso" in inputs, "main.yml must have 'link_iso' input"
        assert inputs["link_iso"].get("required") is True, "link_iso input must be required"


class TestMain1WorkflowPurpose:
    """Validate main1.yml is a diagnostic-only workflow."""

    def test_name_indicates_testing(self):
        data = load_workflow("main1.yml")
        name = data["name"].lower()
        assert "test" in name or "cpu" in name or "ram" in name, (
            "main1.yml should be a diagnostic/test workflow"
        )

    def test_has_no_required_inputs(self):
        data = load_workflow("main1.yml")
        dispatch = get_trigger(data).get("workflow_dispatch")
        if dispatch is not None:
            inputs = dispatch.get("inputs", {})
            for inp_name, inp_def in inputs.items():
                if isinstance(inp_def, dict):
                    assert inp_def.get("required") is not True, (
                        f"main1.yml diagnostic workflow should not require input '{inp_name}'"
                    )

    def test_runs_system_info_commands(self):
        data = load_workflow("main1.yml")
        steps_text = ""
        for job in data["jobs"].values():
            for step in job["steps"]:
                steps_text += step.get("run", "")
        expected_commands = ["lscpu", "free", "lsblk", "df"]
        for cmd in expected_commands:
            assert cmd in steps_text, f"main1.yml should run '{cmd}' for diagnostics"


class TestMain2WorkflowOldOS:
    """Validate main2.yml for old OS support."""

    def test_name_mentions_old_os(self):
        data = load_workflow("main2.yml")
        name = data["name"].lower()
        assert "old" in name or "xp" in name or "win 7" in name, (
            "main2.yml should be named for old OS support"
        )

    def test_ngrok_token_from_secrets(self):
        data = load_workflow("main2.yml")
        full_text = _get_full_text(data)
        assert "secrets.NGROK_AUTH_TOKEN" in full_text, (
            "main2.yml should use secrets.NGROK_AUTH_TOKEN"
        )

    def test_requires_iso_link(self):
        data = load_workflow("main2.yml")
        inputs = get_trigger(data)["workflow_dispatch"].get("inputs", {})
        assert "link_iso" in inputs, "main2.yml must have 'link_iso' input"


class TestMain3WorkflowWin11:
    """Validate main3.yml for Windows 11."""

    def test_name_mentions_windows_11(self):
        data = load_workflow("main3.yml")
        name = data["name"].lower()
        assert "11" in name or "windows" in name, "main3.yml should mention Windows 11"

    def test_ngrok_token_from_secrets(self):
        data = load_workflow("main3.yml")
        full_text = _get_full_text(data)
        assert "secrets.NGROK_AUTH_TOKEN" in full_text, (
            "main3.yml should use secrets.NGROK_AUTH_TOKEN"
        )

    def test_downloads_prebuilt_image(self):
        data = load_workflow("main3.yml")
        steps_text = ""
        for job in data["jobs"].values():
            for step in job["steps"]:
                steps_text += step.get("run", "")
        assert "wget" in steps_text and "qcow2" in steps_text, (
            "main3.yml should download a prebuilt qcow2 image"
        )

    def test_qcow2_url_from_secrets(self):
        data = load_workflow("main3.yml")
        full_text = _get_full_text(data)
        assert "secrets.WINDOWS11_QCOW2_URL" in full_text, (
            "main3.yml should use secrets.WINDOWS11_QCOW2_URL, not a hardcoded URL"
        )


class TestMain4WorkflowWin10LTSC:
    """Validate main4.yml for Windows 10 LTSC."""

    def test_name_mentions_windows_10(self):
        data = load_workflow("main4.yml")
        name = data["name"].lower()
        assert "10" in name or "ltsc" in name, "main4.yml should mention Windows 10 or LTSC"

    def test_ngrok_token_from_secrets(self):
        data = load_workflow("main4.yml")
        full_text = _get_full_text(data)
        assert "secrets.NGROK_AUTH_TOKEN" in full_text, (
            "main4.yml should use secrets.NGROK_AUTH_TOKEN"
        )

    def test_qcow2_url_from_secrets(self):
        data = load_workflow("main4.yml")
        full_text = _get_full_text(data)
        assert "secrets.WINDOWS10_QCOW2_URL" in full_text, (
            "main4.yml should use secrets.WINDOWS10_QCOW2_URL, not a hardcoded URL"
        )


class TestTailWorkflow:
    """Validate tail.yml tailscale workflow."""

    def test_name_mentions_tailscale(self):
        data = load_workflow("tail.yml")
        name = data["name"].lower()
        assert "tailscale" in name, "tail.yml should mention tailscale"

    def test_requires_iso_link(self):
        data = load_workflow("tail.yml")
        inputs = get_trigger(data)["workflow_dispatch"].get("inputs", {})
        assert "link_iso" in inputs, "tail.yml must have 'link_iso' input"

    def test_installs_tailscale(self):
        data = load_workflow("tail.yml")
        steps_text = ""
        for job in data["jobs"].values():
            for step in job["steps"]:
                steps_text += step.get("run", "")
        assert "tailscale" in steps_text, "tail.yml should install tailscale"

    def test_does_not_use_ngrok(self):
        data = load_workflow("tail.yml")
        inputs = get_trigger(data)["workflow_dispatch"].get("inputs", {})
        assert "ngrok" not in inputs, (
            "tail.yml uses tailscale, should not require ngrok"
        )

    def test_uses_uefi_bios(self):
        data = load_workflow("tail.yml")
        steps_text = ""
        for job in data["jobs"].values():
            for step in job["steps"]:
                steps_text += step.get("run", "")
        assert "OVMF" in steps_text or "bios" in steps_text.lower(), (
            "tail.yml should use UEFI/OVMF BIOS"
        )

    def test_tailscale_uses_authkey_from_secrets(self):
        data = load_workflow("tail.yml")
        full_text = _get_full_text(data)
        assert "secrets.TAILSCALE_AUTH_KEY" in full_text, (
            "tail.yml should use secrets.TAILSCALE_AUTH_KEY for tailscale auth"
        )


class TestWorkflowPackageInstalls:
    """Verify all VM workflows install required system packages."""

    VM_WORKFLOWS = ["main.yml", "main2.yml", "main3.yml", "main4.yml", "tail.yml"]

    def _get_all_text(self, name):
        """Get text from workflow steps AND referenced composite actions."""
        data = load_workflow(name)
        text = ""
        for job in data["jobs"].values():
            for step in job["steps"]:
                text += step.get("run", "") + "\n"
                uses = step.get("uses", "")
                if uses.startswith("./.github/actions/"):
                    action_dir = uses.replace("./", "")
                    action_path = WORKFLOWS_DIR.parent.parent / action_dir / "action.yml"
                    if action_path.exists():
                        with open(action_path) as f:
                            action_data = yaml.safe_load(f)
                        for action_step in action_data.get("runs", {}).get("steps", []):
                            text += action_step.get("run", "") + "\n"
        return text

    @pytest.mark.parametrize("workflow", VM_WORKFLOWS)
    def test_installs_qemu_kvm(self, workflow):
        text = self._get_all_text(workflow)
        assert "qemu-kvm" in text, f"{workflow}: must install qemu-kvm package"

    @pytest.mark.parametrize("workflow", VM_WORKFLOWS)
    def test_runs_apt_update(self, workflow):
        text = self._get_all_text(workflow)
        assert "apt update" in text or "apt-get update" in text, (
            f"{workflow}: should run apt update before installing packages"
        )


class TestSecurityBestPractices:
    """Verify security hardening across workflows."""

    NGROK_WORKFLOWS = ["main.yml", "main2.yml", "main3.yml", "main4.yml"]

    def _get_full_text(self, name):
        data = load_workflow(name)
        return str(data)

    @pytest.mark.parametrize("workflow", NGROK_WORKFLOWS)
    def test_ngrok_token_from_secrets(self, workflow):
        full_text = self._get_full_text(workflow)
        assert "secrets.NGROK_AUTH_TOKEN" in full_text, (
            f"{workflow}: ngrok token must come from secrets, not plaintext input"
        )

    @pytest.mark.parametrize("workflow", NGROK_WORKFLOWS)
    def test_no_plaintext_ngrok_input(self, workflow):
        data = load_workflow(workflow)
        trigger = get_trigger(data)
        dispatch = trigger.get("workflow_dispatch")
        if dispatch and isinstance(dispatch, dict):
            inputs = dispatch.get("inputs", {}) or {}
            assert "ngrok" not in inputs, (
                f"{workflow}: ngrok token should NOT be a workflow input (use secrets)"
            )

    def test_vnc_has_password(self):
        """All QEMU commands should enable VNC password auth."""
        for wf in ["main.yml", "main2.yml", "main3.yml", "main4.yml", "tail.yml"]:
            data = load_workflow(wf)
            steps_text = ""
            for job in data["jobs"].values():
                for step in job["steps"]:
                    steps_text += step.get("run", "")
            if "-vnc" in steps_text:
                assert "password=on" in steps_text, (
                    f"{wf}: VNC must be password-protected"
                )
