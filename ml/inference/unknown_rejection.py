import numpy as np
from typing import Dict, Any, Tuple, Optional

class UnknownAttackRejectionPolicy:
    """
    Open-Set Recognition Policy for identifying unseen attack categories excluded from training.
    Combines classifier max confidence probability and Autoencoder reconstruction error.
    Thresholds are strictly tuned on validation data only.
    """
    def __init__(
        self,
        confidence_threshold: float = 0.60,
        reconstruction_threshold: float = 0.05,
        use_confidence_rejection: bool = True,
        use_autoencoder_rejection: bool = True
    ):
        self.confidence_threshold = confidence_threshold
        self.reconstruction_threshold = reconstruction_threshold
        self.use_confidence_rejection = use_confidence_rejection
        self.use_autoencoder_rejection = use_autoencoder_rejection

    def tune_thresholds(
        self,
        val_confidences: np.ndarray,
        val_recon_errors: Optional[np.ndarray] = None,
        conf_percentile: float = 5.0,
        recon_percentile: float = 95.0
    ):
        """
        Tunes thresholds on validation set without looking at held-out test data.
        """
        if len(val_confidences) > 0:
            self.confidence_threshold = float(np.percentile(val_confidences, conf_percentile))
            
        if val_recon_errors is not None and len(val_recon_errors) > 0:
            self.reconstruction_threshold = float(np.percentile(val_recon_errors, recon_percentile))

    def predict_with_rejection(
        self,
        known_class_indices: np.ndarray,
        confidences: np.ndarray,
        reconstruction_errors: Optional[np.ndarray] = None,
        normal_class_idx: int = 0,
        apply_ae_to_normal_only: bool = True,
    ) -> Tuple[np.ndarray, np.ndarray, list]:
        """
        Applies rejection policy.
        - Low classifier confidence rejects any sample.
        - Benign-trained autoencoder reconstruction error only rejects samples predicted
          as normal_class_idx when apply_ae_to_normal_only=True, preventing benign-only
          AE error from overriding high-confidence known attack predictions.
        Returns:
        - final_predictions: Array of class index or -1 for REJECTED_UNKNOWN
        - is_rejected: Boolean mask indicating rejection
        - rejection_reasons: List of strings explaining why sample was accepted/rejected
        """
        num_samples = len(known_class_indices)
        final_preds = known_class_indices.copy()
        is_rejected = np.zeros(num_samples, dtype=bool)
        reasons = []
        
        for i in range(num_samples):
            reject = False
            reason_list = []
            
            # Check 1: Classifier Confidence Rejection
            if self.use_confidence_rejection and confidences[i] < self.confidence_threshold:
                reject = True
                reason_list.append(f"Low classifier confidence ({confidences[i]:.3f} < {self.confidence_threshold:.3f})")
                
            # Check 2: Autoencoder Reconstruction Anomaly Rejection
            ae_applicable = (not apply_ae_to_normal_only) or (int(known_class_indices[i]) == normal_class_idx)
            if self.use_autoencoder_rejection and ae_applicable and reconstruction_errors is not None:
                if reconstruction_errors[i] > self.reconstruction_threshold:
                    reject = True
                    reason_list.append(f"High reconstruction error ({reconstruction_errors[i]:.4f} > {self.reconstruction_threshold:.4f})")
                    
            if reject:
                final_preds[i] = -1
                is_rejected[i] = True
                reasons.append("REJECTED_UNKNOWN: " + "; ".join(reason_list))
            else:
                reasons.append("ACCEPTED_KNOWN")
                
        return final_preds, is_rejected, reasons

    def to_dict(self) -> Dict[str, Any]:
        return {
            "confidence_threshold": self.confidence_threshold,
            "reconstruction_threshold": self.reconstruction_threshold,
            "use_confidence_rejection": self.use_confidence_rejection,
            "use_autoencoder_rejection": self.use_autoencoder_rejection
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "UnknownAttackRejectionPolicy":
        return cls(
            confidence_threshold=data.get("confidence_threshold", 0.60),
            reconstruction_threshold=data.get("reconstruction_threshold", 0.05),
            use_confidence_rejection=data.get("use_confidence_rejection", True),
            use_autoencoder_rejection=data.get("use_autoencoder_rejection", True)
        )
