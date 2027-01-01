#!/bin/bash
# web.sh mix.wav cover.jpg : สร้างหน้าเล่นเรียลไทม์ลง dist/
set -e; cd "$(dirname $0)/.."; R=..; rm -rf dist; mkdir dist; npx esbuild src/player.js --bundle --format=iife --outfile=dist/app.js --log-level=warning
cp $R/SourceArt/Original/{min,pokpong}.glb assets/env.glb assets/motion.bin assets/motion.json dist/; cp $R/Content/Fonts/Kanit-Regular.ttf dist/kanit-400.ttf; cp $R/Content/Fonts/Kanit-SemiBold.ttf dist/kanit-600.ttf; cp $R/Content/Fonts/Kanit-Bold.ttf dist/kanit-800.ttf
cp "$2" dist/cover.jpg; ffmpeg -v error -y -i "$1" -b:a 192k dist/mix.mp3; B=$(cat dist/*.glb dist/motion.* dist/*.ttf | wc -c); sed "s/__BYTES__/$B/" web/index.html > dist/index.html; ls -la dist
