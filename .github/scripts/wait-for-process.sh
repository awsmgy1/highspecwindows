#!/bin/bash
# Shared utility: wait for a process to finish
# Usage: wait-for-process.sh <process_name> [process_name2 ...]
#
# Waits until none of the specified processes are running.

if [ $# -eq 0 ]; then
  echo "Usage: $0 <process_name> [process_name2 ...]"
  exit 1
fi

for process in "$@"; do
  while ps axg | grep -vw grep | grep -w "$process" > /dev/null; do
    sleep 1
  done
done
