import torch
import numpy as np
from typing import Dict, Any, Tuple

def compute_prediction_scores(
    classifier_model: torch.nn.Module,
    X_tensor: torch.Tensor,
    autoencoder_model: torch.nn.Module = None
) -> Dict[str, np.ndarray]:
    """
    Computes classifier probabilities, max confidence, margin, and autoencoder reconstruction errors.
    """
    classifier_model.eval()
    with torch.no_grad():
        logits = classifier_model(X_tensor)
        probs = torch.softmax(logits, dim=1).numpy()
        
    top_indices = np.argmax(probs, axis=1)
    max_probs = np.max(probs, axis=1)
    
    # Margin calculation (diff between top-1 and top-2 prob)
    if probs.shape[1] > 1:
        sorted_probs = np.sort(probs, axis=1)
        margins = sorted_probs[:, -1] - sorted_probs[:, -2]
    else:
        margins = max_probs.copy()
        
    recon_errors = None
    if autoencoder_model is not None:
        autoencoder_model.eval()
        with torch.no_grad():
            errors = autoencoder_model.compute_reconstruction_error(X_tensor)
            recon_errors = errors.numpy()
            
    return {
        "probs": probs,
        "predicted_class_idx": top_indices,
        "confidence": max_probs,
        "margin": margins,
        "reconstruction_error": recon_errors
    }
