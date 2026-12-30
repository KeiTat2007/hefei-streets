#!/bin/bash
# 静音截图：tools/shot.sh 输出前缀 "x,y,z,yaw,pitch;..."
R="$(cd "$(dirname "$0")/.." && pwd -W)"
"$R/tools/engine/godot/Godot_v4.7.2-stable_win64_console.exe" --audio-driver Dummy --path "$R/game" res://src/test/mapview.tscn --resolution ${RES:-1280x800} -- "--views=$2" "--out=$1" ${@:3} 2>&1 | grep -v "^$\|Godot Engine\|Vulkan" | tail -${TAIL:-14}
