#!/bin/sh
# sh scripts/render.sh preview|final   (run make_audio.py and bundle.sh first)
set -e
case "$1" in
 preview) S=0.5; Q=24; OUT=output/Kindify_Demo_Preview.mp4; AB=160k;;
 final)   S=1;   Q=16; OUT=output/Kindify_Demo_Final.mp4;   AB=320k;;
 *) echo "usage: render.sh preview|final"; exit 1;; esac
npx remotion render output/bundle Film "output/_$1.mp4" --muted --codec=h264 --pixel-format=yuv420p --color-space=bt709 --crf=$Q --scale=$S --concurrency=${CONCURRENCY:-4} --log=error
ffmpeg -y -v error -i "output/_$1.mp4" -i assets/audio/master.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a $AB -t 60 -movflags +faststart "$OUT"
rm "output/_$1.mp4"; echo "done $OUT"
