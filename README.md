# AVA: First Pulse

เกม third-person action เล่นเป็น **ปกป้อง** กับ **มิน** นักเรียนทุนของ AVA ที่ต้องสอบภาคสนามต่อหน้าคนดูสองล้านคน 42 ปีหลังคลื่นปฐมภูมิ

![ลานหน้า AVA](Docs/preview_campus.jpg)
![สนาม 07](Docs/preview_town.jpg)
![สเตเดียม](Docs/preview_stadium.jpg)

ภาพทั้งสามเรนเดอร์ใน Blender จากไฟล์ใน `SourceArt/` ไม่ใช่ภาพจากในเกม

มีสองฉบับที่ใช้ตัวละคร ท่าทาง ฉาก บท และกติกาชุดเดียวกัน

| ฉบับ | อยู่ที่ | สถานะ |
|---|---|---|
| **เว็บ** (three.js) | `web/` | เล่นได้ตั้งแต่ต้นจนจบ ทดสอบใน Chromium แล้ว |
| **Unreal Engine 5** | ที่เหลือทั้ง repo | ยังไม่เคยคอมไพล์จริง |

นอกจากเกมยังมี [หนังสั้นฉากสู้](film/AVA_Pokpong_vs_Min.mp4) ปกป้อง vs มิน ราว 3 นาที ต้นฉบับอยู่ใน `film/`

## ฉบับเว็บ

ไม่ต้อง build และไม่ต้องติดตั้งอะไร แต่ต้องเปิดผ่านเว็บเซิร์ฟเวอร์ (ดับเบิลคลิก `index.html` ตรง ๆ ไม่ได้):

```
cd web
python3 -m http.server 8000
```

แล้วเปิด `http://localhost:8000` วางโฟลเดอร์ `web/` บน GitHub Pages, Netlify หรือ itch.io ได้ทันทีเพราะทุก path เป็นแบบ relative

- **คอมพิวเตอร์** ปุ่มตามตารางด้านล่าง ยกเว้นหลบใช้ `C` (หรือแตะ `Shift` ระหว่างสู้) และ `M` ปิดเสียง
- **มือถือ** ลากครึ่งซ้ายเพื่อเดิน ลากครึ่งขวาเพื่อมอง ปุ่มท่าอยู่มุมขวาล่าง
- เซฟเก็บในเบราว์เซอร์ของผู้เล่น เครื่องช้าเกมลดความละเอียดให้เอง หรือเลือกเองในเมนูพักเกม

โฮสต์ที่ไม่ส่งไฟล์ `.bin` ให้ผู้เล่น ให้รัน `python Tools/build_web.py share` แล้วใช้โฟลเดอร์ `web-share/` แทน

ค่าพลังของแต่ละท่าอยู่ที่ `ATTACKS` ใน `web/js/fighter.js` ลำดับเรื่องอยู่ใน `web/js/game.js` ถ้าแก้โมเดลหรือท่าทางใน `SourceArt/` ให้รัน `python Tools/build_web.py` เพื่อแปลงไฟล์ใน `web/assets/` ใหม่

## ฉบับ Unreal Engine 5

> **สถานะ:** โค้ด C++ และสคริปต์ import ยังไม่เคยคอมไพล์หรือรันใน Unreal จริง ตรวจได้แค่ไวยากรณ์กับ header จำลอง การ build ครั้งแรกอาจเจอ error ที่ต้องแก้

### ติดตั้ง

ต้องมี Unreal Engine 5.6 ขึ้นไป และบน Windows ต้องมี Visual Studio 2022 พร้อม workload **Game development with C++**

1. clone repo นี้ไว้ใน path ที่เป็นภาษาอังกฤษ
2. ถ้าใช้ engine รุ่นอื่นที่ไม่ใช่ 5.6 คลิกขวาที่ `AVA.uproject` → **Switch Unreal Engine version…**
3. คลิกขวาที่ `AVA.uproject` → **Generate Visual Studio project files** แล้วเปิด `AVA.sln` เลือก `Development Editor` / `Win64` แล้ว Build
4. เปิด `AVA.uproject` ครั้งแรก editor จะ import ตัวละคร แอนิเมชัน ฉาก และเสียงให้เอง ใช้เวลาหลายนาที
5. ขึ้นข้อความว่าติดตั้งเสร็จแล้วกด **Play** ได้เลย ด่านถูกสร้างตอนเริ่มเล่น แผนที่ใน editor จึงว่างเป็นปกติ

ถ้าต้องการ import ใหม่ทั้งหมด เปิด Output Log เปลี่ยนช่องคำสั่งเป็น **Python** แล้วสั่ง:

```python
import ava_setup; ava_setup.run(force=True)
```

คำสั่งนี้สร้าง DataAsset ใหม่ ค่าที่ปรับไว้ใน `/Game/AVA/Data` จะหาย

## ปุ่มควบคุม

| การกระทำ | คีย์บอร์ด / เมาส์ | จอย (Xbox) |
|---|---|---|
| เดิน / มอง | WASD / เมาส์ | สติ๊กซ้าย / ขวา |
| วิ่งเร็ว | Shift ค้าง | L3 |
| กระโดด | Space | A |
| โจมตีเบา (ต่อได้ 4 จังหวะ) | คลิกซ้าย | X |
| โจมตีหนัก | คลิกขวา | Y |
| หลบ | Ctrl หรือ C | B |
| การ์ด | F ค้าง | LB |
| สกิล 1 / สกิล 2 | Q / R | LT / RT |
| ท่าไม้ตาย (เกจซิงก์เต็ม) | X | RB |
| ล็อกเป้า | คลิกกลาง หรือ T | R3 |
| คุย / ช่วยพลเรือน / ชุบคู่หู | E | D-pad ขึ้น |
| สลับตัวละคร | Tab | D-pad ขวา |
| พักเกม | Esc หรือ P | Start |

| | สกิล 1 | สกิล 2 | ท่าไม้ตาย |
|---|---|---|---|
| **ปกป้อง** | พุ่งชน | ปล่อยแรงที่เก็บไว้ตอนตั้งการ์ด | ถล่มปฐพี |
| **มิน** | กระสุนลม | คลื่นลม ปัดกระสุนกลับ และเติมแรงให้ปกป้องที่ตั้งการ์ดอยู่ | พายุหมุน |

## โลกในเกม

| ในเนื้อเรื่อง | ในระบบเกม |
|---|---|
| Recoil | ใช้พลังแล้วเกจสะสม เต็มเมื่อไหร่ปลอกข้อมือช็อตเจ้าของ |
| ปลอกข้อมือยับยั้งคลื่น | ใช้พลังในลานโรงเรียนไม่ได้ ปลอกจะร้องเตือน ปลดล็อกตอนสอบ |
| เกณฑ์สอบ 3 ข้อ | ความเสียหายต่อเมือง ทีมเวิร์ก และความไว้ใจของผู้ชม |
| Gear Lab | ใช้เครดิตอัปเกรดปลอก 4 แบบ |
| สามขั้วอำนาจ | ทางเลือกหลังบอสนำไปสู่ฉากจบ 3 แบบ |

ลำดับการเล่น: ลานโรงเรียน → อพยพพลเรือน → คุมสี่แยก → KERBEROS ในสเตเดียม → ผลสอบ

## ปรับแต่ง

| อยากแก้ | แก้ที่ |
|---|---|
| ดาเมจ ความอึด แรงผลัก Recoil ของแต่ละท่า | `DA_*` ใน `/Game/AVA/Data` หรือตาราง `ATTACKS` ใน `Content/Python/ava_setup.py` |
| จังหวะโดน / ต่อคอมโบ / อมตะตอนหลบ | Notify State บน montage |
| บทพูด | `Tools/build_story.py` หรือ `Content/AVAData/story.json` |
| ผังด่าน | `Tools/build_env.py` หรือ `Content/AVAData/level.json` |
| ท่าทาง | `Tools/anim_library.py` แล้วรัน `Tools/build_characters.py` |

โค้ดอยู่ใน `Source/AVA`: `Core` (ผู้กำกับเกม อินพุต เซฟ), `Combat` (คอมโบ hitbox แอนิเมชัน), `Characters`, `World`, `UI`

เครื่องมือใน `Tools/` ใช้ Python กับ `pip install bpy numpy pillow` เมื่อสร้างไฟล์ใน `SourceArt/` ใหม่แล้วต้อง import ใหม่ใน editor

## หนังสั้นฉากสู้ (`film/`)

ทุกเฟรมคำนวณจากเวลาโดยตรง จึงเรนเดอร์กี่เฟรมต่อวินาทีก็ได้และได้ภาพเดิมทุกครั้ง เปิดเซิร์ฟเวอร์ที่รากของ repo แล้วเข้า `film/index.html?play` เพื่อดูสดในเบราว์เซอร์

ท่าต่อสู้ทำเป็นขั้น ๆ:

1. **วาดโครง stickman** ท่าคีย์อยู่ใน `film/js/moves.js` (จังหวะง้าง ปะทะ เลยเป้า) และเรียงเป็นคิวในไฟล์ `act*.js`
2. **ให้โครงขยับอย่างมีน้ำหนัก** `film/js/stick.js` ปักเท้ากับพื้น สั่งก้าวเมื่อตัวเลื่อนไกล เล็งมือเท้าให้ถึงเป้าตรงเฟรมปะทะ แล้วใส่แรงตามและแรงสะท้อน
3. **ส่งข้อต่อเข้ากระดูกโมเดล** `Rig.solve` หมุนกระดูกให้ข้อต่อตรงกับโครง ภาพร่างกับโมเดลจึงเป็นท่าเดียวกันทุกเฟรม (`film/AVA_stickman.mp4` คือภาพร่างของฉบับแรก 74 วินาที)

เสียงเอฟเฟกต์เป็นไฟล์ CC0 จาก OpenGameArt รายชื่อผู้สร้างและลิงก์อยู่ใน `SourceArt/Audio/cc0/CREDITS.md` ส่วนดนตรีเป็นของโปรเจกต์เอง จังหวะกระแทกและฝีเท้าอ่านเวลาจากโครง stickman โดยตรง

ท่าเดิน วิ่ง และจังหวะโยกตัวตอนตั้งการ์ดมาจากโมชันแคปเจอร์ของคนจริง (`Tools/build_mocap.py` → `film/assets/gait.json`, ใช้ใน `film/js/gait.js`): The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217. ไฟล์ BVH แปลงโดย Bruce Hahne

```bash
STICK=1 node Tools/film_render.js sheet out.jpg 480 4 'trade:*16'       # ภาพร่าง stickman ของช็อต
BONES=1 node Tools/film_render.js sheet out.jpg 640 4 'trade:*16'       # โมเดลจริงมีกระดูก stickman ทับ
node Tools/film_render.js strobe out.jpg 1900 'trade:0:2:8'             # ท่าเรียงจังหวะ มองข้าง
python3 Tools/build_film.py                                   # แปลง GLB ใน SourceArt/Original เป็น film/assets
node Tools/film_render.js sheet out.jpg 640 4 'titan:*8'      # ภาพรวมของช็อตเดียว ใช้ตรวจงาน
for i in 0 1 2 3; do node Tools/film_render.js frames FRAMES 1920 60 $i/4 & done; wait
node Tools/film_render.js info info.json && python3 Tools/build_film_audio.py info.json film.wav
ffmpeg -framerate 60 -i FRAMES/%05d.jpg -i film.wav -c:v libx264 -crf 20 -pix_fmt yuv420p -c:a aac -b:a 192k -shortest film.mp4
```

| ไฟล์ | หน้าที่ |
| --- | --- |
| `film/js/moves.js` `stick.js` | คลังท่าโครง stickman และตัวทำให้โครงเคลื่อนไหว |
| `film/js/act0.js` `act1.js` `act1b.js` `act2.js` `act3.js` `act3b.js` | ท่า กล้อง และ VFX ของแต่ละช็อต แก้จังหวะหรือมุมกล้องที่นี่ |
| `film/js/director.js` | เวลาช้าเร็ว หยุดภาพตอนกระแทก กล้องสั่น |
| `film/js/actor.js` `rig.js` | ตัวละคร เส้นขอบ สเมียร์ แขนพลังยักษ์ ปลอกข้อมือที่เปิดได้ |
| `film/js/fx.js` `post.js` `stage.js` | เอฟเฟกต์ ภาพหลังเรนเดอร์ เมืองและท้องฟ้า |

## แก้ปัญหา

- **"could not be compiled" ตอนเปิดโปรเจกต์** — build จาก Visual Studio แล้วดู error แรกสุดในแท็บ Output
- **กด Play แล้วตัวละครไม่ขึ้น** — asset ยังไม่ถูก import ค้นคำว่า `[AVA]` ใน Output Log แล้วสั่ง import ใหม่
- **ตัวละครหันผิดทางหรือขนาดผิด** — ดูค่า import FBX ใน `fbx_options` ของ `ava_setup.py`

three.js r180 ใช้ภายใต้ MIT License (`web/vendor/LICENSE`) ฟอนต์ Kanit ใช้ภายใต้ SIL Open Font License (`Content/Fonts`) เสียงและเพลงสังเคราะห์จาก `Tools/build_audio.py`
