#!/bin/bash
# film.sh frames_dir [fps] [workers] : เรนเดอร์ทั้งเรื่องแบบขนาน (หยุดแล้วรันต่อได้)
cd "$(dirname $0)/.."; F=$1; FPS=${2:-24}; N=${3:-4}; mkdir -p $F; TOT=${TOTAL:-3200}; CH=40
seq 0 $CH $TOT | xargs -P $N -I{} sh -c 'e=$(({}+'$CH')); n=$(ls '$F' | awk -F. -v a={} -v b=$e "\$2==\"jpg\" && NF==2 && \$1+0>=a && \$1+0<b" | wc -l); [ $n -ge '$CH' ] || node tools/render.mjs seq '$F' 1920 1080 '$FPS' {} $e 2>&1 | grep -iE "err|error" | cut -c1-200'
