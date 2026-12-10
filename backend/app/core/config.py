"""Cau hinh duong dan 4 checkpoint best.pt, metadata 27 loai nam va benchmark 4 mo hinh."""
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]
WEBSITE_DIR = BACKEND_DIR.parent
WORKSPACE_ROOT = WEBSITE_DIR.parent
ML_ROOT = WORKSPACE_ROOT / "MACHINE LEARNING"


def _first_existing(*candidates: Path) -> Path:
    for path in candidates:
        if path.exists():
            return path
    return candidates[0]


TEST_DATA_DIR = _first_existing(
    WEBSITE_DIR / "data" / "mushroom-27-data" / "test",
    ML_ROOT / "data" / "mushroom-27-data" / "test",
)

CORS_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:4173",
    "http://127.0.0.1:4173",
]

MAX_UPLOAD_BYTES = 15 * 1024 * 1024  # 15 MB
ALLOWED_IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}

EDIBLE, POISONOUS, INEDIBLE, UNCERTAIN = "edible", "poisonous", "inedible", "uncertain"
EDIBLE_CONFIDENCE_THRESHOLD = 75.0
CROSS_RISK_POISONOUS_THRESHOLD = 15.0

EDIBILITY_VI = {
    EDIBLE: "Ăn được",
    POISONOUS: "Độc",
    INEDIBLE: "Không ăn được",
    UNCERTAIN: "Không chắc chắn / Cần kiểm tra lại",
}

SPECIES_INFO = {
    "Amanita calyptroderma":     ("Coccora",                       EDIBLE),
    "Amanita flavoconia":        ("Yellow patches",                POISONOUS),
    "Amanita velosa":            ("Springtime amanita",            EDIBLE),
    "Artomyces pyxidatus":       ("Crown-tipped coral",            EDIBLE),
    "Boletus pallidus":          ("Pale bolete",                   EDIBLE),
    "Boletus rex-veris":         ("Spring king bolete",            EDIBLE),
    "Cantharellus californicus": ("California golden chanterelle", EDIBLE),
    "Cantharellus cinnabarinus": ("Cinnabar chanterelle",          EDIBLE),
    "Clitocybe nuda":            ("Wood blewit",                   EDIBLE),
    "Coprinus comatus":          ("Shaggy mane",                   EDIBLE),
    "Entoloma abortivum":        ("Aborted entoloma",              EDIBLE),
    "Flammulina velutipes":      ("Enoki / velvet shank",          EDIBLE),
    "Grifola frondosa":          ("Maitake",                       EDIBLE),
    "Hericium coralloides":      ("Coral tooth fungus",            EDIBLE),
    "Hygrophoropsis aurantiaca": ("False chanterelle",             POISONOUS),
    "Hypomyces lactifluorum":    ("Lobster mushroom",              EDIBLE),
    "Ischnoderma resinosum":     ("Resinous polypore",             INEDIBLE),
    "Laetiporus sulphureus":     ("Chicken of the woods",          EDIBLE),
    "Mycena haematopus":         ("Bleeding fairy helmet",         INEDIBLE),
    "Omphalotus illudens":       ("Jack-o'-lantern",               POISONOUS),
    "Omphalotus olivascens":     ("Western jack-o'-lantern",       POISONOUS),
    "Phlebia tremellosa":        ("Jelly rot",                     INEDIBLE),
    "Psilocybe pelliculosa":     ("Conifer psilocybe",             POISONOUS),
    "Retiboletus ornatipes":     ("Ornate-stalked bolete",         EDIBLE),
    "Sarcomyxa serotina":        ("Late oyster",                   EDIBLE),
    "Stropharia ambigua":        ("Questionable stropharia",       INEDIBLE),
    "Suillus spraguei":          ("Painted suillus",               EDIBLE),
}

MODEL_CONFIGS = [
    {
        "id": "densenet201",
        "name": "DenseNet-201",
        "family": "DenseNet",
        "author": "Hiếu",
        "checkpoint_path": _first_existing(
            WEBSITE_DIR / "models" / "densenet201" / "best.pt",
            ML_ROOT / "DenseNet - Hiếu" / "densenet201_v2" / "best.pt",
        ),
        "params_m": 18.14,
        "checkpoint_mb": 70.5,
        "input_size": 224,
        "preprocess": "Resize(256) → CenterCrop(224)",
        "val_top1": 91.91,
        "test_top1_single": 92.70,
        "test_top1_tta": 92.70,
        "test_top5": 98.73,
        "macro_f1": 92.69,
        "edible_vs_not_acc": 97.14,
        "dangerous_errors": 23,
        "best_epoch": 173,
        "epochs_trained": 200,
        "color": "#2563eb",
    },
    {
        "id": "vgg19_bn",
        "name": "VGG19-BN",
        "family": "VGG",
        "author": "Nhật (Phi)",
        "checkpoint_path": _first_existing(
            WEBSITE_DIR / "models" / "vgg19_bn" / "best.pt",
            ML_ROOT / "VGG - Phi" / "outputs" / "vgg19_bn" / "best.pt",
        ),
        "params_m": 20.57,
        "checkpoint_mb": 78.5,
        "input_size": 224,
        "preprocess": "Resize(256) → CenterCrop(224)",
        "val_top1": 92.24,
        "test_top1_single": 91.83,
        "test_top1_tta": 91.98,
        "test_top5": 99.44,
        "macro_f1": 91.83,
        "edible_vs_not_acc": 96.83,
        "dangerous_errors": 21,
        "best_epoch": 181,
        "epochs_trained": 200,
        "color": "#7c3aed",
    },
    {
        "id": "mobilenetv4_se",
        "name": "MobileNetV4-Conv-Medium-SE",
        "family": "MobileNet",
        "author": "Oanh",
        "checkpoint_path": _first_existing(
            WEBSITE_DIR / "Oanh_MobileNetV4_SE_Final" / "best.pt",
            WEBSITE_DIR / "models" / "mobilenetv4_se" / "best.pt",
            ML_ROOT / "MobileNet - Oanh" / "Oanh_MobileNetV4_SE_Final" / "best.pt",
        ),
        "params_m": 10.08,
        "checkpoint_mb": 38.9,
        "input_size": 256,
        "preprocess": "Resize(293) → CenterCrop(256)",
        "val_top1": 90.52,
        "test_top1_single": 91.19,
        "test_top1_tta": 91.51,
        "test_top5": 98.17,
        "macro_f1": 91.15,
        "edible_vs_not_acc": 97.06,
        "dangerous_errors": 17,
        "best_epoch": 89,
        "epochs_trained": 92,
        "color": "#059669",
    },
    {
        "id": "res2net50_cbam",
        "name": "Res2Net50-v1b-CBAM",
        "family": "ResNet",
        "author": "Duyên",
        "checkpoint_path": _first_existing(
            WEBSITE_DIR / "models" / "res2net50_cbam" / "best.pt",
            ML_ROOT / "ResNet-Duyên" / "best.pt",
        ),
        "params_m": 26.24,
        "checkpoint_mb": 100.5,
        "input_size": 256,
        "preprocess": "ResizePad(256, train_mean)",
        "val_top1": 89.86,
        "test_top1_single": 88.97,
        "test_top1_tta": 89.60,
        "test_top5": 98.41,
        "macro_f1": 89.00,
        "edible_vs_not_acc": None,
        "dangerous_errors": None,
        "best_epoch": 61,
        "epochs_trained": 81,
        "color": "#ea580c",
    },
]
