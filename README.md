<div dir="rtl">

# CT2Reel 🩻 — من صورة مفراس إلى ريل ثلاثي الأبعاد

أداة مفتوحة المصدر تاخذ صورة **مفراس (CT)** أو **رنين (MRI)**، وتفصل الأعضاء بالذكاء الاصطناعي باستخدام [TotalSegmentator](https://github.com/wasserth/TotalSegmentator). بعدها تحوّل الأعضاء لنماذج ثلاثية الأبعاد، وتبني منها مشهد سينمائي بـ **Blender**، وتطلع **ريل عمودي 9:16** جاهز للإنستغرام والتيك توك. الريل بيه كتابة عربية متحركة وموسيقى مولّدة بالكود.

<p align="center"><img src="docs/demo.gif" width="300" alt="عرض توضيحي"></p>

![مراحل الريل](docs/preview.jpg)

## ✨ شنو تسوي

| المرحلة | التفاصيل |
|---|---|
| 1. تجهيز الصورة | تقبل **مجلد DICOM** أو ملف `.nii` / `.nii.gz`. ملفات DICOM تتحول لـ NIfTI، وهذا يحذف اسم المريض ورقمه |
| 2. التقطيع | TotalSegmentator يحدد لحد **117 تركيب** تشريحي: أعضاء، عظام، عضلات، أوعية دموية |
| 3. النماذج 3D | كل عضو يتحول لـ mesh ناعم وملوّن حسب نوعه |
| 4. المشهد | شريحة المفراس ← خط مسح يكشف الأعضاء ← دوران 360° ← الأعضاء تنفصل وترجع |
| 5. الصوت | موسيقى إلكترونية تتولد بالكود، بدون أي مشاكل حقوق |
| 6. الكتابة | عناوين عربية بتأثير توهج، وعداد للتراكيب، وتنبيه طبي. كلها تتعدل من ملف JSON |

## 🖥️ المتطلبات

- **Windows / Linux / macOS**
- **Python 3.10 إلى 3.12**
- **Blender 4.2 أو أحدث** (مجرّبة على 5.3)
- **ffmpeg**: إذا مو منصّب، الأداة تستخدم نسخة `imageio-ffmpeg` تلقائياً
- **كرت NVIDIA**: اختياري، بس يسرّع التقطيع هواي. بدونه استخدم `--fast`

## 🚀 التنصيب السريع (ويندوز)

```bat
git clone https://github.com/YOUR_GITHUB/ct2reel.git
cd ct2reel
setup.bat
```

`setup.bat` يسوي بيئة بايثون منفصلة باسم `venv`. إذا لگى كرت NVIDIA ينصّب PyTorch بدعم CUDA، وبعدها ينصّب باقي المكتبات.

<details>
<summary>تنصيب يدوي (لينكس / ماك / ويندوز)</summary>

```bash
python -m venv venv
# ويندوز: venv\Scripts\activate    لينكس/ماك: source venv/bin/activate
# كرت NVIDIA (بما فيها سلسلة RTX 50):
pip install torch --index-url https://download.pytorch.org/whl/cu128
# بدون كرت شاشة:
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
```
</details>

## ▶️ الاستخدام

**أسهل طريقة (ويندوز):** اسحب مجلد DICOM أو ملف `.nii.gz` وأفلته فوق `make_reel.bat`.

**من سطر الأوامر:**

```bash
# مفراس من مجلد DICOM
python run.py --input "D:\scans\patient01\DICOM" --out work

# ملف NIfTI، بالنموذج السريع (مناسب للمعالج)
python run.py --input scan.nii.gz --out work --fast

# صورة رنين MRI
python run.py --input mri.nii.gz --out work --mr

# معاينة سريعة بنصف الدقة
python run.py --input scan.nii.gz --out work --preview

# تحديد مسار Blender يدوياً
python run.py --input scan.nii.gz --blender "D:\blender\blender.exe"
```

النتيجة تطلع بـ `work/reel.mp4`. وبنفس المجلد تلگى:
- `scene.blend`: المشهد كامل، تفتحه وتعدّل عليه ببلندر
- `meshes/`: نماذج الأعضاء بصيغة OBJ، تستخدمها بأي برنامج 3D
- `frames/`: صور الإطارات بدون كتابة

إذا وقفت الأداة بالنص، أعد نفس الأمر وتكمل من المرحلة اللي وقفت عندها.

| الخيار | الوظيفة |
|---|---|
| `--fast` | نموذج 3mm، أسرع بـ 5 مرات تقريباً |
| `--mr` | لصور الرنين المغناطيسي |
| `--cpu` | تشغيل على المعالج حتى لو أكو كرت شاشة (يفعّل `--fast` تلقائياً، و `--full` يلغيه) |
| `--frames` / `--fps` | طول الريل. الافتراضي 300 إطار بـ 30fps، يعني 10 ثواني |
| `--samples` | جودة الرندر. الافتراضي 48 |
| `--captions` | ملف كتابة مخصص |
| `--name` | اسم ملف الفيديو |

## ✍️ تعديل الكتابة

عدّل ملف `config/captions.json`. التوقيتات مكتوبة كنسبة من طول الريل، من 0 إلى 1. وتگدر تستخدم بالنص:
- `{count}`: عدد التراكيب اللي انلگت
- `{organs}`: أسماء أهم الأعضاء بالعربي

## 🗂️ بنية المشروع

```
run.py               ← الأمر الرئيسي
ct2reel/
  segment.py         ← تحويل DICOM + TotalSegmentator
  meshes.py          ← الأعضاء ← نماذج OBJ
  anatomy.py         ← ألوان وأسماء عربية للتراكيب
  ct_slice.py        ← شريحة المفراس للمشهد الافتتاحي
  render.py          ← تشغيل Blender بالخلفية
  music.py           ← توليد الموسيقى
  overlay.py         ← الكتابة العربية والترميز
blender/scene.py     ← بناء المشهد والأنيميشن داخل Blender
config/captions.json ← نصوص الريل
```

## ⚠️ تنبيه طبي وخصوصية

- هذه الأداة **للتعليم وصناعة المحتوى فقط**. هي **ليست جهازاً طبياً**، ولا تُستخدم للتشخيص أو العلاج.
- قبل ما تنشر أي صورة لمريض حقيقي، لازم تاخذ **موافقته**. الأداة تحذف بيانات DICOM الشخصية، بس الصورة نفسها تبقى تخص صاحبها.
- الأفضل تستخدم صورك الشخصية، أو بيانات مفتوحة. مثلاً `example_ct.nii.gz` من مستودع TotalSegmentator.

## 📜 الرخص والشكر

- كود CT2Reel: رخصة **MIT**، راجع [LICENSE](LICENSE).
- [TotalSegmentator](https://github.com/wasserth/TotalSegmentator): رخصة Apache-2.0. إذا تستخدمه ببحث، اذكر المصدر:
  Wasserthal J. et al., *TotalSegmentator: Robust Segmentation of 104 Anatomic Structures in CT Images*, Radiology: AI, 2023.
- خط [Cairo](https://github.com/Gue3bara/Cairo): رخصة SIL Open Font License 1.1، راجع `assets/fonts/OFL.txt`.

---

<p align="center">
تطوير <b>X Office</b> — <a href="https://saz4.com">saz4.com</a> · <a href="https://instagram.com/_svi7_">@_svi7_</a>
</p>

</div>

---

## English

**CT2Reel** turns a CT or MRI scan (DICOM folder or NIfTI) into a vertical 9:16 3D anatomy reel:
[TotalSegmentator](https://github.com/wasserth/TotalSegmentator) segments up to 117 structures → smooth coloured meshes → an animated Blender scene (CT slice → scan-line reveal → 360° orbit → exploded view) → Arabic motion captions + code-generated music → `reel.mp4`.

```bash
setup.bat                                   # Windows: venv + PyTorch (CUDA if NVIDIA) + deps
python run.py --input scan.nii.gz --out work [--fast] [--mr] [--preview]
```

Requires Python 3.10–3.12 and Blender 4.2+. Captions are editable in `config/captions.json`.
For education and content creation only — **not a medical device**. MIT licensed. Made by **X Office** · [saz4.com](https://saz4.com)
