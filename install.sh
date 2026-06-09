#!/usr/bin/env bash
set -euo pipefail

if [ -z "${DROPBOX_QCOW2_URL:-}" ]; then
  echo "ERROR: Set DROPBOX_QCOW2_URL to the full Dropbox download link for a.qcow2" >&2
  exit 1
fi

sudo wget -O a.qcow2 "$DROPBOX_QCOW2_URL"
sudo qemu-system-x86_64 -M q35,usb=on -device usb-tablet -cpu host,+avx -smp sockets=1,cores=2,threads=2 -m 8192M -device virtio-balloon-pci -object memory-backend-ram,size=8192M,id=m0 -device qxl-vga,vgamem_mb=1024 -device intel-hda -device hda-duplex -device virtio-net-pci,netdev=n0 -netdev user,id=n0 -boot c -device virtio-serial-pci -device virtio-rng-pci -enable-kvm -drive file=a.qcow2 -vnc :0,password=on -monitor unix:/tmp/qemu-monitor.sock,server,nowait
VNC_PASS=$(head -c 6 /dev/urandom | base64 | tr -dc 'a-zA-Z0-9' | head -c 8)
echo "set_password vnc ${VNC_PASS}" | socat - UNIX-CONNECT:/tmp/qemu-monitor.sock
echo "VNC password: ${VNC_PASS}"
