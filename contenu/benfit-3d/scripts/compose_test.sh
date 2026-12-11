#!/bin/bash
# Test v3 : images 3D -> clip 9:16 1080x1920 : vitesse réelle, puis ralenti x0,5 (images intermédiaires calculées).
# Usage : bash compose_test.sh DOSSIER_IMAGES sortie.mp4 [premiere_image]
set -e
D=$1; OUT=$2; S=${3:-1}
TMP=$(mktemp -d)
ffmpeg -v error -y -framerate 30 -start_number $S -i $D/f_%04d.png \
  -vf "scale=1080:1920:flags=lanczos,format=yuv420p" -c:v libx264 -crf 14 -preset slow $TMP/real.mp4
ffmpeg -v error -y -i $TMP/real.mp4 -vf "minterpolate=fps=60:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1,setpts=2*PTS,fps=30,format=yuv420p" \
  -c:v libx264 -crf 14 -preset slow $TMP/slow.mp4
printf "file '%s'\nfile '%s'\n" $TMP/real.mp4 $TMP/slow.mp4 > $TMP/l.txt
ffmpeg -v error -y -f concat -safe 0 -i $TMP/l.txt -c copy -movflags +faststart $OUT
rm -rf $TMP; echo "OK $OUT"
