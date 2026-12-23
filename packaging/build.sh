#!/bin/bash
# Makes both installers in release/. Usage: packaging/build.sh TOOLS   (TOOLS: see packaging/BUILDING.txt)
set -eu
H=$(cd "$(dirname "$0")/.." && pwd); T=$1; V=$(sed -n "s/.*VERSION='\([^']*\)'.*/\1/p" "$H/dq8rando_gui.py"); O=$(mktemp -d "$T/out.XXXX"); trap 'rm -rf "$O"' EXIT; mkdir -p "$H/release"
mkdir "$O/src"; cp "$H"/dq8rando.py "$H"/dq8rando_gui.py "$H"/tools/hd6.py "$H"/packaging/icon.* "$H"/packaging/README.txt "$O/src"; cp "$T/win/python/LICENSE.txt" "$O/src/PYTHON-LICENSE.txt"; cd "$O"
opts() { echo --noconfirm --clean --log-level ERROR --onedir --windowed --contents-directory randomizer_files --icon src/icon.ico --add-data src/icon.png:. --add-data src/README.txt:. --add-data src/PYTHON-LICENSE.txt:. --paths src; }
"$T/lin/python/bin/python3" -m PyInstaller $(opts) --name "DQ8 Randomizer" --distpath lin --workpath wl --specpath . src/dq8rando_gui.py
"$T/wine.sh" "$T/win/python/python.exe" -m PyInstaller $(opts) --name "DQ8 Randomizer" --distpath win --workpath ww --specpath . src/dq8rando_gui.py
cp src/README.txt "win/DQ8 Randomizer/"
S="$H/release/DQ8 Randomizer Setup (Linux).run"; n=$(wc -l < "$H/packaging/setup.sh"); sed "s/@LINES@/$((n+1))/" "$H/packaging/setup.sh" > "$S"; tar cz --owner=0 --group=0 -C "lin/DQ8 Randomizer" . >> "$S"; chmod +x "$S"
w() { "$T/wine.sh" winepath -w "$1" 2>/dev/null | tr -d '\r\n'; }
"$T/wine.sh" "$T"/nsis/nsis-3.10/makensis.exe /V2 "/DAPP=$(w "$O/win/DQ8 Randomizer")" "/DICON=$(w "$O/src/icon.ico")" "/DSIDE=$(w "$H/packaging/side.bmp")" "/DVERSION=$V" "/DOUT=$(w "$H/release")\\DQ8 Randomizer Setup (Windows).exe" "$(w "$H/packaging/setup.nsi")"
ls -l "$H/release"
