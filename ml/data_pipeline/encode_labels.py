import numpy as np
from typing import List, Dict, Set, Any

class LabelEncoderMapper:
    """
    Maps categorical string labels into integer class indices.
    Supports known training classes and explicit unknown/held-out designations.
    """
    def __init__(self, normal_label: str = "BenignTraffic"):
        self.normal_label = normal_label
        self.known_classes: List[str] = []
        self.held_out_classes: List[str] = []
        self.label_to_idx: Dict[str, int] = {}
        self.idx_to_label: Dict[int, str] = {}
        self.is_fitted = False

    def fit(self, all_labels: List[str], held_out_classes: List[str]) -> "LabelEncoderMapper":
        self.held_out_classes = sorted(list(set(held_out_classes)))
        
        # Known classes = unique labels in dataset excluding held-out attacks
        unique_labels = sorted(list(set(all_labels)))
        self.known_classes = [lbl for lbl in unique_labels if lbl not in self.held_out_classes]
        
        if self.normal_label not in self.known_classes:
            raise ValueError(f"Normal traffic label '{self.normal_label}' must be present in known training classes.")
            
        self.label_to_idx = {lbl: idx for idx, lbl in enumerate(self.known_classes)}
        self.idx_to_label = {idx: lbl for idx, lbl in enumerate(self.known_classes)}
        self.is_fitted = True
        return self

    def transform(self, labels: List[str]) -> np.ndarray:
        if not self.is_fitted:
            raise RuntimeError("LabelEncoderMapper is not fitted.")
            
        encoded = []
        for lbl in labels:
            if lbl in self.label_to_idx:
                encoded.append(self.label_to_idx[lbl])
            else:
                # -1 represents unknown/held-out class index
                encoded.append(-1)
        return np.array(encoded, dtype=np.int64)

    def inverse_transform(self, indices: List[int]) -> List[str]:
        return [self.idx_to_label.get(idx, "UNKNOWN_ATTACK") for idx in indices]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "normal_label": self.normal_label,
            "known_classes": self.known_classes,
            "held_out_classes": self.held_out_classes,
            "label_to_idx": self.label_to_idx,
            "idx_to_label": self.idx_to_label
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "LabelEncoderMapper":
        encoder = cls(normal_label=data["normal_label"])
        encoder.known_classes = data["known_classes"]
        encoder.held_out_classes = data["held_out_classes"]
        encoder.label_to_idx = {k: int(v) for k, v in data["label_to_idx"].items()}
        encoder.idx_to_label = {int(k): v for k, v in data["idx_to_label"].items()}
        encoder.is_fitted = True
        return encoder
