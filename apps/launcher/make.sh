#!/bin/bash
set -eu
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
gcc -Os -fpie -fno-ident -ffreestanding -fshort-wchar -fno-asynchronous-unwind-tables -fno-stack-protector -mno-red-zone -S main.c -o "$work/main.s"
sed -i "s/.*\\.section.*rodata.*/.text/" "$work/main.s"
as "$work/main.s" -o "$work/main.o"
objdump -r "$work/main.o"
objcopy -R .note.GNU-stack -O pe-x86-64 "$work/main.o" "$work/main.obj"
for dll in kernel32 shell32 user32; do
 case "$dll" in
 kernel32) names="GetModuleFileNameW ExitProcess";;
 shell32) names="ShellExecuteW";;
 user32) names="MessageBoxW";;
 esac
 echo "LIBRARY $dll.dll" > "$work/$dll.def"
 echo EXPORTS >> "$work/$dll.def"
 for name in $names; do echo "$name" >> "$work/$dll.def"; done
 ld -mi386pep --dll -o "$work/$dll.dll" --out-implib "$work/$dll.a" "$work/$dll.def" 2>/dev/null || test -s "$work/$dll.a"
done
ld -mi386pep -s --image-base 0x400000 --subsystem windows --entry start -o "$work/launcher.exe" "$work/main.obj" "$work/"*.a
python pack.py "$work/launcher.exe"
