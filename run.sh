#!/bin/sh
root=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd) || exit 1
export PYTHONPATH="$root/src${PYTHONPATH:+:$PYTHONPATH}"

case "${1:-}" in
    asm) shift; exec python3 -m uvm.assembler "$@" ;;
    vm) shift; exec python3 -m uvm.interpreter "$@" ;;
    test) shift; exec python3 -m unittest discover -s "$root/tests" -v "$@" ;;
    *) printf 'Использование: %s {asm|vm|test}\n' "$0" >&2; exit 2 ;;
esac
