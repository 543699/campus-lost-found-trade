"""SmartFind YOLOv8 label order, from checkpoint 9584ffc8."""
LABELS = (
    ("Apple-Pencil", "苹果触控笔"), ("Bag", "书包"), ("Calculator", "计算器"),
    ("Charging-cable", "充电线"), ("Earphones", "耳机"), ("Glasses", "眼镜"),
    ("Keyboard", "键盘"), ("Keys", "钥匙"), ("Laptop", "笔记本电脑"),
    ("Lecture-notes", "课堂讲义"), ("Markers", "马克笔"), ("Mobile phone", "手机"),
    ("Mouse", "鼠标"), ("PC", "台式电脑"), ("Pen", "笔"), ("Screen", "显示器"),
    ("StudentID_card", "校园卡"), ("Wallet", "钱包"), ("Watch", "手表"),
    ("Water bottle", "水杯"), ("iPad-Air", "iPad Air"), ("iPad-Pro", "iPad Pro"),
)
CLASS_IDS = {name: i for i, (_, name) in enumerate(LABELS)}
# Use only when the local World branch is explicitly enabled.
WORLD_PROMPTS = {
    "行李箱": "suitcase", "雨伞": "umbrella", "笔记本": "notebook",
    "书籍": "book", "充电宝": "power bank", "帽子": "hat",
    "衣服": "clothing", "羽毛球拍": "badminton racket", "U盘": "USB flash drive",
}

# Descriptive prompts disambiguate e.g. a computer mouse from an animal.
PROMPTS = {
    "书包": "backpack", "眼镜": "eyeglasses or sunglasses", "鼠标": "computer mouse",
    "键盘": "computer keyboard", "台式电脑": "desktop computer", "显示器": "computer monitor",
    "手表": "wristwatch", "笔": "writing pen", "钥匙": "set of metal keys",
    "校园卡": "student ID card", "充电线": "USB charging cable",
}


def choose_prediction(smart, world, semantic):
    """Compare agreement first. Detector scores and CLIP probabilities differ in scale."""
    candidates = [x for x in (smart, world) if x is not None]
    if semantic is None:
        return max(candidates, key=lambda x: x[2], default=None)
    for detection in candidates:
        if detection[0] == semantic[0]:
            return detection
    if world and world[2] >= 0.65:
        return world
    if semantic[2] >= 0.55:
        return semantic
    # An ambiguous image should invite manual classification.
    return None
