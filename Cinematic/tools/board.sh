#!/bin/bash
# board.sh out.jpg i0 i1 [us]  : แผ่นรวมช็อต
O=$(mktemp -d); L=(); for i in $(seq $2 $3); do for u in ${4:-.15 .5 .85}; do L+=("$i:$u"); done; done
node "$(dirname $0)/render.mjs" still $O ${W:-480} ${H:-270} "${L[@]}" && python3 - "$O" "$1" "${COLS:-6}" "${L[@]}" <<'P'
import sys; from PIL import Image, ImageDraw
d,o,c,*L=sys.argv[1:]; c=int(c); im=[Image.open(f"{d}/{x.replace(':','_')}.jpg") for x in L]; w,h=im[0].size
s=Image.new('RGB',(w*c,h*-(-len(L)//c)))
for i,(x,m) in enumerate(zip(L,im)): ImageDraw.Draw(m).text((4,3),x,fill=(255,255,0)); s.paste(m,(i%c*w,i//c*h))
s.thumbnail((2000,2000)); s.save(o,quality=88)
P
rm -rf $O
