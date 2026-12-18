# المصادر والتراخيص

| الأصل | المصدر | الترخيص |
|---|---|---|
| محرك Godot 4 | godotengine.org | MIT |
| خط Noto Kufi Arabic (Regular/Bold) | Google Noto Fonts (حزمة fonts-noto-core) | SIL Open Font License 1.1 |
| خط Aref Ruqaa (كتابة ماجد على ظهر صُغير) | github.com/google/fonts (ofl/arefruqaa) | SIL Open Font License 1.1 |
| خط Lalezar (عناوين) | github.com/google/fonts (ofl/lalezar) | SIL Open Font License 1.1 |
| البطل الورقي صُغير وعتاده، والسرير ولزّوق وأشياء تحت السرير (assets/sughayyir/) | مصنوعة في Blender بسكربتات tools/blender/hero_paper.py و bed_game.py | جزء من المشروع |
| الأثاث (سرير، كتب، خزائن، مكتب، سجاد…) | KayKit Furniture Bits + Kenney Starter Kit (انظر تحت) | CC0 |
| العناصر الباقية مؤقتاً بالكود (السلايم، الوحوش، البوس، الكيس، الأقلام، الشراب…) | `src/world`, `src/enemies`, `src/slime` — تنتظر الحزم (انظر ASSETS.md) | جزء من المشروع |
| الخامات (خشب، قماش، ورق، كرتون، سجاد، بلاستيك) | شيدر إجرائي `src/world/surface.gdshader` | جزء من المشروع |
| المؤثرات الصوتية والموسيقى | مولّدة بالكود وقت التشغيل (`src/game.gd`) | جزء من المشروع |

ما استُخدمت إضافات Phantom Camera ولا Beehave (السبب في README).


## حزم المجسمات (CC0)
- **KayKit – Furniture Bits 1.0** — Kay Lousberg (www.kaylousberg.com) — CC0 1.0. المصدر: github.com/KayKit-Game-Assets/KayKit-Furniture-Bits-1.0 . مجهزة بـ tools/blender/prep_furniture.py إلى assets/kaykit_furniture/.
- **Kenney – Starter Kit 3D Platformer** (brick, coin, flag) — Kenney (www.kenney.nl) — المجسمات CC0، والكود MIT. المصدر: github.com/KenneyNL/Starter-Kit-3D-Platformer . في assets/kenney_starter/.
- **Quaternius – Ultimate Monsters** (CC0) — Google Drive ما زال يرفض التنزيل (تجاوز الحصة). وُجدت نسخة من وحوش Quaternius المتحركة (منها Yeti بحركات وقوف/مشي/عضّة/ضربة/موت) في github.com/luisfpatrocinio/MinimonsArena (مجلد Monsters)؛ لم تُدمج بعد.
- **Kenney – Toy Car Kit** (CC0) — Kenney (www.kenney.nl). المصدر: kenney.nl/assets/toy-car-kit . الأصل في assets/kenney_toys/ (مع License.txt)، ومجهز بـ tools/blender/prep_kenney.py إلى assets/sughayyir/ub_toy_car_kenney.glb (سيارة اللعبة تحت السرير).
- **Kenney – Furniture Kit / Food Kit / Mini Characters** (CC0) — نُزّلت للمراجعة، ولم يُستخدم منها شي في اللعبة بعد.

## مستودعات مرجعية
- **GDQuest – godot-4-3d-third-person-controller** — الكود MIT، والأصول CC-BY 4.0 © GDQuest. مرجع للتحكم والكاميرا والتصويب (لم يُنسخ منه كود أو أصول بعد).
- **GDQuest – godot-4-juicy-attack** — الكود MIT، والأصول CC-BY 4.0 © GDQuest. مرجع لإحساس الضربات (hit-stop، اهتزاز، وميض) — سيُستخدم مع الوحوش الجديدة.
- **selgesel – godot4-third-person-controller** — MIT © 2021 Selgesel. مرجع لتحكم اللمس.
- **KenneyNL – Starter-Kit-3D-Platformer** — الكود MIT © 2023 Kenney، المجسمات CC0. مرجع للقفز والمنصات، ومنه مجسمات الطوب والعملة والعلم.

## أدوات
- **Blender 5.3.1** (وحدة بايثون bpy، GPL) — استُخدم كأداة لتجهيز الأصول فقط؛ لا شيء منه داخل اللعبة.
