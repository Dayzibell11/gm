# ปกป้อง VS มิน

ฉากต่อสู้ 2 นาที 10 วินาที เริ่มจากหมัดธรรมดา ไล่ไปถึงการปลดปลอกข้อมือกักพลังและจบที่ระดับคอสมิก

| ไฟล์ | คืออะไร |
|---|---|
| `out/Pokpong_VS_Min_1080p.mp4` | หนังเต็มเรื่อง 1920×1080 24 fps พร้อมเสียง (ไฟล์ใหญ่ ไม่ได้เก็บใน git) |
| `out/Pokpong_Fight_Anim.glb` | ปกป้องพร้อมท่าต่อสู้ 16 คลิป (`Fight_01_standoff` ถึง `Fight_16_ending`) |
| `out/Min_Fight_Anim.glb` | มินพร้อมท่าต่อสู้ 15 คลิป (ไม่มี `Fight_11_comet` เพราะช่วงนั้นมินไม่อยู่ในฉาก) |

ใช้โครงกระดูก 49 ชิ้นเดิม คลิปเดิม Idle / Walk / Guard ยังอยู่ครบ ชื่อคลิปเลขเดียวกันของสองคนเล่นคู่กันได้ โดยวางทั้งคู่ไว้ที่จุดกำเนิดเดียวกัน เพราะระยะเดินอยู่ในกระดูก `Hips` แล้ว
ใบหน้า ออร่า ฝุ่น และกล้อง เป็นส่วนของหนัง ไม่ได้อยู่ใน GLB

## สร้างใหม่

ต้องมี Node 20+, Python 3 (numpy, scipy), ffmpeg และ Playwright + Chromium

```bash
cd Cinematic && npm install
git clone https://github.com/una-dinosauria/cmu-mocap ../../cmu-mocap
export CACHE=.cache; python3 tools/clips.py ../../cmu-mocap .cache
python3 tools/bake.py                          # ท่า → assets/motion.bin
python3 tools/qa.py                            # หาข้อต่อที่กระตุก
python3 tools/export_glb.py out                # GLB ของทั้งสองคน
tools/film.sh frames 24 4                      # ภาพทุกเฟรม หยุดแล้วรันต่อได้
node tools/render.mjs info info.json && python3 tools/mix.py info.json music mix.wav
ffmpeg -framerate 24 -i frames/%05d.jpg -i mix.wav -c:v libx264 -crf 18 -pix_fmt yuv420p -c:a aac -b:a 256k -shortest out.mp4
tools/web.sh mix.wav frames/02415.jpg          # หน้าเล่นเรียลไทม์ → dist/
```

## คัตสไตล์คีย์แอนิเมชั่น (27 วิ)

คิวอยู่ใน `tools/takes_g.py` กล้อง ฉาก และจังหวะอยู่ใน `src/genga.js` (ภาพเดินบน 2s/3s, `snap` = ง้างยาว ออกหมัดไว ค้างตอนโดน)

```bash
python3 tools/bake.py genga
export GENGA=1
TOTAL=649 tools/film.sh frames_g 24 3
node tools/render.mjs info ginfo.json && python3 tools/mix_g.py ginfo.json music gmix.wav
```

## คัต "เงาวันเก่า" (41 วิ, 60 fps)

มวยประชิดตัวล้วนในมิติหิน ตัดสลับกับตอนซ้อมกันวันเก่าด้วยท่าเดียวกัน จบด้วยฝ่ามือที่ถึงตัวพร้อมกัน คิวอยู่ใน `tools/takes_d.py` กล้อง ฉาก และจังหวะอยู่ใน `src/duet.js`

```bash
python3 tools/bake.py duet
export GENGA=duet
for i in $(seq 0 60 2460); do node tools/render.mjs seq frames_d 1920 1080 60 $i $((i+60)); done   # แบ่งรันขนานได้
node tools/render.mjs info dinfo.json && python3 tools/mix_d.py dinfo.json music dmix.wav
```

## ตรวจแขน

`python3 tools/arms.py standoff final d_main ...` รายงานช่วงที่ศอกพับผิดทาง ข้อมือหักเกิน หรือศอกกางผิดธรรมชาติ ตัวแก้อยู่ใน `ik()` ของ `tools/choreo.py`

## แก้ตรงไหน

- ท่าและจังหวะปะทะ: `tools/takes.py`
- มุมกล้อง บทพูด เอฟเฟกต์ ลำดับช็อต: `src/film.js`
- สีหน้า: `src/face.js`
- เสียง: `tools/mix.py`

ที่มาและสัญญาอนุญาตอยู่ใน `CREDITS.md`
