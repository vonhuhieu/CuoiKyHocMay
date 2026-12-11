"""Fat Service dieu phoi du doan song song 4 mo hinh, tinh dong thuan va quan ly anh mau."""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import time
from typing import Dict, List, Tuple

from PIL import Image

from app.core.config import (
    ALLOWED_IMAGE_EXTS,
    EDIBLE,
    EDIBLE_CONFIDENCE_THRESHOLD,
    EDIBILITY_VI,
    INEDIBLE,
    POISONOUS,
    SPECIES_INFO,
    TEST_DATA_DIR,
    UNCERTAIN,
)
from app.entities.prediction_result import (
    ComparePredictionResponse,
    ConsensusSummary,
    CrossRiskWarning,
    SampleImageItem,
    SingleModelPrediction,
)
from app.mappers.prediction_mapper import PredictionMapper
from app.repositories.base_model_repository import BaseModelRepository
from app.services.image_validation_service import ImageValidationService
from app.services.model_registry_service import ModelRegistryService

_DEMO_SPECIES = [
    "Amanita flavoconia",        # Doc
    "Omphalotus illudens",       # Doc
    "Psilocybe pelliculosa",     # Doc
    "Cantharellus californicus", # An duoc
    "Grifola frondosa",          # An duoc
    "Laetiporus sulphureus",     # An duoc
    "Artomyces pyxidatus",       # An duoc
    "Mycena haematopus",         # Khong an duoc
]


class PredictionService:
    def __init__(self, registry: ModelRegistryService) -> None:
        self.registry = registry
        self._sample_map: Dict[str, Tuple[SampleImageItem, Path]] = {}
        self._build_sample_catalog()

    def _build_sample_catalog(self) -> None:
        self._sample_map.clear()
        if not TEST_DATA_DIR.is_dir():
            return
        idx = 1
        for species in _DEMO_SPECIES:
            sdir = TEST_DATA_DIR / species
            if not sdir.is_dir():
                continue
            imgs = sorted(p for p in sdir.iterdir() if p.is_file() and p.suffix.lower() in ALLOWED_IMAGE_EXTS)
            if not imgs:
                continue
            chosen = imgs[len(imgs) // 3]
            sample_id = f"sample_{idx}"
            common_name, edibility = SPECIES_INFO.get(species, ("Unknown", INEDIBLE))
            item = SampleImageItem(
                id=sample_id,
                species=species,
                common_name=common_name,
                edibility=edibility,
                edibility_vi=EDIBILITY_VI.get(edibility, "Không xác định"),
                filename=chosen.name,
                image_url=f"/api/samples/{sample_id}/image",
            )
            self._sample_map[sample_id] = (item, chosen)
            idx += 1

    def list_samples(self) -> List[SampleImageItem]:
        return [pair[0] for pair in self._sample_map.values()]

    def get_sample_path(self, sample_id: str) -> Path:
        if sample_id not in self._sample_map:
            raise ValueError(f"Không tìm thấy ảnh mẫu '{sample_id}'.")
        return self._sample_map[sample_id][1]

    def _run_one(self, repo: BaseModelRepository, image: Image.Image, tta: bool, top_k: int) -> SingleModelPrediction:
        t0 = time.perf_counter()
        probs, class_names = repo.predict_proba(image, tta=tta)
        latency_ms = (time.perf_counter() - t0) * 1000.0
        return PredictionMapper.to_single_model_prediction(
            model_cfg=repo.cfg,
            probs=probs,
            class_names=class_names,
            latency_ms=latency_ms,
            top_k=top_k,
        )

    @staticmethod
    def _build_consensus(results: List[SingleModelPrediction]) -> ConsensusSummary:
        votes = Counter(r.top1.scientific_name for r in results)
        prob_sums: Dict[str, float] = defaultdict(float)
        for r in results:
            prob_sums[r.top1.scientific_name] += r.top1.probability

        agreed_species = max(
            votes.keys(),
            key=lambda sp: (votes[sp], prob_sums[sp] / max(votes[sp], 1)),
        )
        vote_count = votes[agreed_species]
        avg_conf = round(prob_sums[agreed_species] / vote_count, 2)
        common_name, edibility = SPECIES_INFO.get(agreed_species, ("Unknown", INEDIBLE))

        fastest = min(results, key=lambda r: r.latency_ms)
        most_conf = max(results, key=lambda r: r.top1.probability)
        any_poisonous = any(r.top1.edibility == POISONOUS for r in results)
        any_inedible = any(r.top1.edibility == INEDIBLE for r in results)

        # Aggregate Top-3 poisonous cross-risk warnings across all loaded models
        cross_map: Dict[str, CrossRiskWarning] = {}
        for r in results:
            for w in r.cross_risk_warnings:
                prev = cross_map.get(w.species)
                if prev is None or w.probability > prev.probability:
                    cross_map[w.species] = w
        consensus_cross_risks = sorted(cross_map.values(), key=lambda w: w.probability, reverse=True)
        any_cross_risk = len(consensus_cross_risks) > 0

        low_conf_edible = edibility == EDIBLE and avg_conf < EDIBLE_CONFIDENCE_THRESHOLD
        if edibility == EDIBLE and (low_conf_edible or any_poisonous or any_cross_risk):
            display_edibility = UNCERTAIN
            display_edibility_vi = EDIBILITY_VI[UNCERTAIN]
        else:
            display_edibility = edibility
            display_edibility_vi = EDIBILITY_VI.get(edibility, "Không xác định")

        return ConsensusSummary(
            agreed_species=agreed_species,
            common_name=common_name,
            edibility=edibility,
            edibility_vi=EDIBILITY_VI.get(edibility, "Không xác định"),
            display_edibility=display_edibility,
            display_edibility_vi=display_edibility_vi,
            low_confidence_edible=low_conf_edible,
            cross_risk_warnings=consensus_cross_risks,
            any_cross_risk_warning=any_cross_risk,
            vote_count=vote_count,
            total_models=len(results),
            avg_confidence=avg_conf,
            any_poisonous_warning=any_poisonous,
            any_inedible_warning=any_inedible,
            fastest_model=fastest.model_name,
            fastest_latency_ms=fastest.latency_ms,
            highest_confidence_model=most_conf.model_name,
            highest_confidence=most_conf.top1.probability,
        )

    def predict_from_bytes(
        self, data: bytes, filename: str, tta: bool = False, top_k: int = 5
    ) -> ComparePredictionResponse:
        repos = self.registry.get_loaded_repositories()
        if not repos:
            raise RuntimeError("Chưa có mô hình nào được nạp thành công.")

        image = ImageValidationService.validate_and_decode(data, filename)
        w, h = image.size

        t_all = time.perf_counter()
        with ThreadPoolExecutor(max_workers=len(repos)) as pool:
            futures = [pool.submit(self._run_one, repo, image, tta, top_k) for repo in repos]
            results = [f.result() for f in futures]
        total_ms = round((time.perf_counter() - t_all) * 1000.0, 1)

        consensus = self._build_consensus(results)
        return ComparePredictionResponse(
            filename=filename or "uploaded_image.jpg",
            image_width=w,
            image_height=h,
            tta=tta,
            total_latency_ms=total_ms,
            consensus=consensus,
            results=results,
        )

    def predict_sample(self, sample_id: str, tta: bool = False, top_k: int = 5) -> ComparePredictionResponse:
        path = self.get_sample_path(sample_id)
        return self.predict_from_bytes(path.read_bytes(), path.name, tta=tta, top_k=top_k)
