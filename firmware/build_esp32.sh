#!/usr/bin/env bash
# Compile the firmware for the ESP32-S3-WROOM-1-N8 with arduino-cli.
#
#   firmware/build_esp32.sh            # build into firmware/build/
#   firmware/build_esp32.sh -u -p /dev/ttyUSB0   # build and flash over J5
#
# Needs arduino-cli and the Espressif core:
#   arduino-cli config add board_manager.additional_urls \
#     https://espressif.github.io/arduino-esp32/package_esp32_index.json
#   arduino-cli core update-index && arduino-cli core install esp32:esp32
# Tested with cores 3.3.13 and 2.0.17: both build with no warnings under
# -Wall -Wextra. Extra arduino-cli arguments (such as --config-file) go in
# ARDUINO_CLI_FLAGS.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
cli="${ARDUINO_CLI:-arduino-cli}"
read -r -a flags <<< "${ARDUINO_CLI_FLAGS:-}"

# arduino-cli builds sketches: wrap src/main.cpp in a sketch folder
sketch="$(mktemp -d)/achilles"
mkdir -p "$sketch"
cp "$here/src/main.cpp" "$sketch/main.cpp"
echo "// sketch shell: the firmware is main.cpp" > "$sketch/achilles.ino"

props=(--build-property "compiler.cpp.extra_flags=-Wall -Wextra")
if command -v ctags >/dev/null && [ -n "${USE_SYSTEM_CTAGS:-}" ]; then
  props+=(--build-property "runtime.tools.ctags.path=$(dirname "$(command -v ctags)")")
fi

"$cli" "${flags[@]}" compile \
  -b esp32:esp32:esp32s3:CDCOnBoot=cdc,FlashSize=8M \
  --library "$here/lib/achilles_core" \
  --warnings all "${props[@]}" \
  --output-dir "$here/build" \
  ${1:+"$@"} \
  "$sketch"
