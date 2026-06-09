"""Tests for install.sh shell script validation."""

import re
import stat


class TestInstallScriptExists:
    """Verify install.sh is present and well-formed."""

    def test_file_exists(self, install_script):
        assert install_script.exists(), "install.sh must exist in repo root"

    def test_file_is_not_empty(self, install_script):
        content = install_script.read_text()
        assert len(content.strip()) > 0, "install.sh must not be empty"

    def test_file_has_two_commands(self, install_script):
        lines = [l.strip() for l in install_script.read_text().splitlines() if l.strip()]
        assert len(lines) >= 2, "install.sh should have at least 2 command lines"


class TestInstallScriptContent:
    """Validate commands inside install.sh."""

    def test_downloads_qcow2_image(self, install_script):
        content = install_script.read_text()
        assert "wget" in content, "install.sh should use wget to download"
        assert ".qcow2" in content, "install.sh should download a .qcow2 image"

    def test_uses_qemu_system(self, install_script):
        content = install_script.read_text()
        assert "qemu-system-x86_64" in content, "install.sh should invoke qemu-system-x86_64"

    def test_enables_kvm(self, install_script):
        content = install_script.read_text()
        assert "-enable-kvm" in content, "install.sh should enable KVM acceleration"

    def test_configures_vnc(self, install_script):
        content = install_script.read_text()
        assert "-vnc" in content, "install.sh should configure VNC display"

    def test_allocates_memory(self, install_script):
        content = install_script.read_text()
        mem_match = re.search(r"-m\s+(\d+)([GM]?)", content)
        assert mem_match, "install.sh should specify memory with -m flag"
        mem_value = int(mem_match.group(1))
        mem_unit = mem_match.group(2)
        if mem_unit == "G":
            mem_mb = mem_value * 1024
        else:
            mem_mb = mem_value
        assert mem_mb >= 1024, "Memory should be at least 1024MB"

    def test_configures_cpu_smp(self, install_script):
        content = install_script.read_text()
        assert "-smp" in content or "-cpu" in content, (
            "install.sh should configure CPU via -smp or -cpu"
        )

    def test_uses_q35_machine_type(self, install_script):
        content = install_script.read_text()
        assert "q35" in content, "install.sh should use q35 machine type"

    def test_has_virtio_balloon(self, install_script):
        content = install_script.read_text()
        assert "virtio-balloon" in content, (
            "install.sh should include virtio-balloon for memory management"
        )

    def test_download_url_uses_env_var(self, install_script):
        content = install_script.read_text()
        assert "DROPBOX_QCOW2_URL" in content, (
            "install.sh should reference DROPBOX_QCOW2_URL env var for the download URL"
        )

    def test_no_hardcoded_credentials(self, install_script):
        content = install_script.read_text().lower()
        sensitive_patterns = ["token=", "secret=", "api_key="]
        for pattern in sensitive_patterns:
            assert pattern not in content, (
                f"install.sh should not contain hardcoded credentials ({pattern})"
            )

    def test_vnc_password_protected(self, install_script):
        content = install_script.read_text()
        assert "password=on" in content, (
            "install.sh VNC should have password authentication enabled"
        )
