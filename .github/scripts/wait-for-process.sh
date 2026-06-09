#!/bin/bash
set -euo pipefail

# Shared utility: wait for a process to finish
# Usage: wait-for-process.sh <process_name> [process_name2 ...]
#
# Waits until none of the specified processes are running.
# Exits with an error if no process names are provided.

if [ $# -eq 0 ]; then
  echo "ERROR: No process names specified" >&2
  echo "Usage: $0 <process_name> [process_name2 ...]" >&2
  exit 1
fi

for process in "$@"; do
  echo "Waiting for process '$process' to finish..."
  while pgrep -x "$process" > /dev/null 2>&1; do
    sleep 1
  done
  echo "Process '$process' has exited."
done
