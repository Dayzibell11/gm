# AVA: First Pulse

เกม third-person action บน Unreal Engine 5 เล่นเป็น **ปกป้อง** กับ **มิน** นักเรียนทุนของ AVA ที่ต้องสอบภาคสนามต่อหน้าคนดูสองล้านคน 42 ปีหลังคลื่นปฐมภูมิ

![ลานหน้า AVA](Docs/preview_campus.jpg)
![สนาม 07](Docs/preview_town.jpg)
![สเตเดียม](Docs/preview_stadium.jpg)

ภาพทั้งสามเรนเดอร์ใน Blender จากไฟล์ใน `SourceArt/` ไม่ใช่ภาพจากในเกม

> **สถานะ:** โค้ด C++ และสคริปต์ import ยังไม่เคยคอมไพล์หรือรันใน Unreal จริง ตรวจได้แค่ไวยากรณ์กับ header จำลอง การ build ครั้งแรกอาจเจอ error ที่ต้องแก้

## ติดตั้ง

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

## เมืองแฟนตาซี

ชุด asset เมืองใหญ่ 560 x 560 ม. แยกจากด่านของเกมหลัก สร้างด้วย Blender 5.3 ทั้งรูปทรงและ texture (ไม่มีไฟล์ของบุคคลที่สาม)

![ตลาดกลางเมือง](Docs/fantasy_market.jpg)
![เมืองจากมุมสูง](Docs/fantasy_aerial.jpg)
![ในโรงเตี๊ยม](Docs/fantasy_in_tavern.jpg)

ภาพเรนเดอร์ใน Blender ไม่ใช่ภาพจากใน Unreal มุมอื่นอยู่ใน `Docs/fantasy_*.jpg`

| มีอะไร | จำนวน |
|---|---|
| mesh (FBX) | 233 ชิ้น: อาคาร 42 แบบ ของตกแต่ง เฟอร์นิเจอร์ ต้นไม้ เรือ สัตว์ และชาวเมือง 17 แบบ |
| texture PBR 1024 px | 37 ชุด (สี / normal / AO-rough-metal) + splat map ของพื้นดิน |
| อาคารในเมือง | 209 หลัง ประตู 233 บาน ทุกบานเดินผ่านได้ |
| ความมีชีวิต | ชาวเมือง 317 คนตามจุดต่าง ๆ และอีก 55 คนเดินไปมา พร้อมสัตว์ เรือ นกนางนวล กังหัน และควันไฟ |
| ย่าน | ตลาดและเมืองเก่า ท่าเรือ เนินปราสาท ผาจอมเวทกับเกาะลอย ป่าเอลฟ์ ทะเลทราย หมู่บ้านหิมะ ไร่นา |

เปิดดูหรือแก้ทั้งเมืองใน Blender 5.3 ได้ที่ `SourceArt/FantasyCity/city.blend`

ในบ้านมีห้อง บันได และเฟอร์นิเจอร์จริง หอคอยขึ้นบันไดเวียนได้ถึงยอด

### ใส่ใน Unreal

Build โปรเจกต์ตามหัวข้อติดตั้งก่อน เปิด Output Log เปลี่ยนช่องคำสั่งเป็น **Python** แล้วสั่ง:

```python
import fantasy_city_setup as fc; fc.run()
```

สคริปต์จะ import ทุกอย่างเข้า `/Game/FantasyCity` แล้วสร้างแผนที่ `L_FantasyCity` เปิดแผนที่แล้วกด **Play** เพื่อเดินสำรวจ (WASD, เมาส์, Shift วิ่ง, Space กระโดด) ประตูเปิดค้างไว้ กังหัน เรือ นก และชาวเมืองเคลื่อนไหวด้วย Level Sequence

> **สถานะ:** ไฟล์ FBX นำเข้ากลับใน Blender ได้ถูกขนาด และสคริปต์ผ่านการไล่ลำดับกับ API จำลองเท่านั้น ยังไม่เคยรันหรือคอมไพล์ (`FantasyWalker.cpp`) ใน Unreal จริง

### แก้และสร้างใหม่

```
pip install bpy numpy scipy pillow
python3 Tools/fantasy_city/build.py textures      # texture
python3 Tools/fantasy_city/build.py export        # FBX + ผังเมือง
python3 Tools/fantasy_city/build.py blend SourceArt/FantasyCity/city.blend   # ไฟล์ Blender ทั้งเมือง
python3 Tools/fantasy_city/check_enter.py         # ตรวจว่าเดินเข้าทุกอาคารและขึ้นทุกชั้นได้
python3 Tools/fantasy_city/web_export.py OUT      # ข้อมูลสำหรับหน้าเดินชมในเบราว์เซอร์ (Tools/fantasy_city/web)
```

| อยากแก้ | แก้ที่ |
|---|---|
| ผังเมือง ถนน ภูมิประเทศ | `layout.py` |
| อาคาร | `buildings.py`, `arch.py` |
| ของตกแต่ง ต้นไม้ ผู้คน | `props.py` |
| ลวดลายพื้นผิว | `textures.py` |

## แก้ปัญหา

- **"could not be compiled" ตอนเปิดโปรเจกต์** — build จาก Visual Studio แล้วดู error แรกสุดในแท็บ Output
- **กด Play แล้วตัวละครไม่ขึ้น** — asset ยังไม่ถูก import ค้นคำว่า `[AVA]` ใน Output Log แล้วสั่ง import ใหม่
- **ตัวละครหันผิดทางหรือขนาดผิด** — ดูค่า import FBX ใน `fbx_options` ของ `ava_setup.py`

ฟอนต์ Kanit ใช้ภายใต้ SIL Open Font License (`Content/Fonts`) เสียงและเพลงสังเคราะห์จาก `Tools/build_audio.py`
