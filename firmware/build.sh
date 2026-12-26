#!/bin/sh
# Build both boards with the arduino-cli that ships in Arduino IDE. Output: build/base/*.uf2, build/yoke/*.uf2
cd "$(dirname "$0")" || exit 1
CLI="/c/Program Files/Arduino IDE/resources/app/lib/backend/resources/arduino-cli.exe"
for b in ${1:-base yoke}; do
  "$CLI" compile --fqbn rp2040:rp2040:rpipico2 --library core --library hw --warnings default --build-path "build/$b.tmp" --output-dir "build/$b" "$b" || exit 1
done
