import numpy as np
from ml.inference.unknown_rejection import UnknownAttackRejectionPolicy

def test_rejection_policy_confidence_threshold():
    policy = UnknownAttackRejectionPolicy(confidence_threshold=0.8, use_autoencoder_rejection=False)
    known_indices = np.array([0, 1, 2])
    confidences = np.array([0.95, 0.50, 0.85])
    
    final_preds, is_rejected, reasons = policy.predict_with_rejection(known_indices, confidences)
    
    assert not is_rejected[0]
    assert is_rejected[1] # Low confidence rejected
    assert final_preds[1] == -1
    assert not is_rejected[2]


def test_benign_autoencoder_does_not_override_confident_known_attack():
    policy = UnknownAttackRejectionPolicy(
        confidence_threshold=0.5,
        reconstruction_threshold=3.0,
        use_confidence_rejection=True,
        use_autoencoder_rejection=True,
    )
    # Sample 0: Benign with low MSE -> accepted
    # Sample 1: Benign with high MSE -> rejected by AE
    # Sample 2: Confident known attack with high MSE -> MUST NOT be overridden by benign-only AE
    # Sample 3: Low-confidence known attack -> rejected by confidence
    known_indices = np.array([0, 0, 5, 5])
    confidences = np.array([0.95, 0.92, 0.96, 0.30])
    recon_errors = np.array([0.8, 8.5, 15.2, 1.0])

    final_preds, is_rejected, _ = policy.predict_with_rejection(
        known_indices,
        confidences,
        recon_errors,
        normal_class_idx=0,
        apply_ae_to_normal_only=True,
    )

    assert not is_rejected[0]
    assert is_rejected[1]
    assert final_preds[1] == -1
    assert not is_rejected[2]
    assert final_preds[2] == 5
    assert is_rejected[3]
    assert final_preds[3] == -1
