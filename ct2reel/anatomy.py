"""Groups, colours and Arabic names for TotalSegmentator structures (CT `total` and MR `total_mr`)."""

GROUP_SPREAD = {  # how far each group flies out in the explode shot
    "bones": 0.55, "muscles": 1.4, "organs": 1.0, "lungs": 0.9,
    "heart": 0.7, "arteries": 0.35, "veins": 0.35, "brain": 0.6,
}

# exact-name colours (hex) and Arabic names
ORGANS = {
    "liver": ("#7A1F1F", "الكبد"),
    "spleen": ("#5E1F4F", "الطحال"),
    "kidney_left": ("#C0563B", "الكلية اليسرى"),
    "kidney_right": ("#C0563B", "الكلية اليمنى"),
    "stomach": ("#F0A36B", "المعدة"),
    "colon": ("#D9A066", "القولون"),
    "small_bowel": ("#F2BFA0", "الأمعاء الدقيقة"),
    "duodenum": ("#EFB07A", "الاثنا عشري"),
    "urinary_bladder": ("#F5D547", "المثانة"),
    "gallbladder": ("#2F9E44", "المرارة"),
    "pancreas": ("#F7C873", "البنكرياس"),
    "adrenal_gland_left": ("#FFB000", "الغدة الكظرية"),
    "adrenal_gland_right": ("#FFB000", "الغدة الكظرية"),
    "prostate": ("#C77DFF", "البروستات"),
    "esophagus": ("#E8907A", "المريء"),
    "trachea": ("#9AD1D4", "القصبة الهوائية"),
    "thyroid_gland": ("#E76F51", "الغدة الدرقية"),
    "spinal_cord": ("#FFF3B0", "الحبل الشوكي"),
    "heart": ("#C1121F", "القلب"),
    "brain": ("#F4C2C2", "الدماغ"),
    "aorta": ("#E01E37", "الأبهر"),
    "inferior_vena_cava": ("#2D6CDF", "الوريد الأجوف السفلي"),
    "superior_vena_cava": ("#2D6CDF", "الوريد الأجوف العلوي"),
    "kidney_cyst_left": ("#7FDBFF", "كيس كلوي"),
    "kidney_cyst_right": ("#7FDBFF", "كيس كلوي"),
}

BONE = "#E9DFC9"
MUSCLE = "#B23A48"
ARTERY = "#E01E37"
VEIN = "#2D6CDF"
LUNG = "#F4A6B8"


def info(name):
    """Return (group, hex colour, arabic name or None) for a structure name."""
    n = name.lower()
    if n == "heart" or n.startswith("atrial_appendage"):
        return "heart", ORGANS["heart"][0], "القلب"
    if n.startswith("lung"):
        return "lungs", LUNG, "الرئة"
    if n == "brain":
        return "brain", ORGANS["brain"][0], "الدماغ"
    if n.startswith(("vertebrae", "rib_", "hip_", "femur", "sacrum", "costal", "humerus",
                     "scapula", "clavicula", "sternum", "skull", "spine", "vertebra")):
        return "bones", BONE, None
    if n.startswith(("autochthon", "gluteus", "iliopsoas", "quadriceps", "sartorius")):
        return "muscles", MUSCLE, None
    if n in ORGANS:
        grp = "arteries" if n == "aorta" else "veins" if "vena" in n else "organs"
        return grp, ORGANS[n][0], ORGANS[n][1]
    if "artery" in n or "trunk" in n:
        return "arteries", ARTERY, None
    if "vein" in n or "vena" in n:
        return "veins", VEIN, None
    return "organs", "#D8C3A5", None
