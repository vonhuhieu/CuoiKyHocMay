"""Service quan ly vong doi va trang thai nap cua 4 mo hinh."""
from typing import Dict, List, Type

import torch

from app.core.config import MODEL_CONFIGS
from app.entities.model_info import ModelInfo
from app.repositories.base_model_repository import BaseModelRepository
from app.repositories.densenet_repository import DenseNetRepository
from app.repositories.mobilenet_repository import MobileNetRepository
from app.repositories.res2net_repository import Res2NetRepository
from app.repositories.vgg_repository import VGGRepository

_REPO_CLASSES: Dict[str, Type[BaseModelRepository]] = {
    "densenet201": DenseNetRepository,
    "vgg19_bn": VGGRepository,
    "mobilenetv4_se": MobileNetRepository,
    "res2net50_cbam": Res2NetRepository,
}


class ModelRegistryService:
    def __init__(self) -> None:
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self._repos: List[BaseModelRepository] = []

    def load_all(self) -> None:
        self._repos = []
        for cfg in MODEL_CONFIGS:
            repo_cls = _REPO_CLASSES[cfg["id"]]
            repo = repo_cls(cfg, self.device)
            try:
                if not repo.ckpt_path.is_file():
                    raise FileNotFoundError(f"Không tìm thấy checkpoint: {repo.ckpt_path}")
                repo.load()
                print(f"[ModelRegistry] Loaded {cfg['name']} ({self.device}) <- {repo.ckpt_path.name}", flush=True)
            except Exception as exc:
                repo.loaded = False
                repo.error = str(exc)
                print(f"[ModelRegistry] FAILED {cfg['name']}: {exc}", flush=True)
            self._repos.append(repo)

    def get_repositories(self) -> List[BaseModelRepository]:
        return self._repos

    def get_loaded_repositories(self) -> List[BaseModelRepository]:
        return [r for r in self._repos if r.loaded]

    def get_model_infos(self) -> List[ModelInfo]:
        infos: List[ModelInfo] = []
        for repo in self._repos:
            c = repo.cfg
            infos.append(
                ModelInfo(
                    id=c["id"],
                    name=c["name"],
                    family=c["family"],
                    author=c["author"],
                    loaded=repo.loaded,
                    error=repo.error,
                    device=str(self.device),
                    params_m=c["params_m"],
                    checkpoint_mb=c["checkpoint_mb"],
                    input_size=c["input_size"],
                    preprocess=c["preprocess"],
                    val_top1=c["val_top1"],
                    test_top1_single=c["test_top1_single"],
                    test_top1_tta=c["test_top1_tta"],
                    test_top5=c["test_top5"],
                    macro_f1=c["macro_f1"],
                    edible_vs_not_acc=c["edible_vs_not_acc"],
                    dangerous_errors=c["dangerous_errors"],
                    best_epoch=c["best_epoch"],
                    epochs_trained=c["epochs_trained"],
                    color=c["color"],
                )
            )
        return infos
