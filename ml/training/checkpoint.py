import os
import torch
from typing import Dict, Any, Optional

def save_checkpoint(
    path: str,
    model: torch.nn.Module,
    config: Dict[str, Any],
    input_dim: int,
    num_classes: Optional[int] = None,
    extra_metadata: Optional[Dict[str, Any]] = None
):
    """
    Saves PyTorch model state_dict along with explicit architecture metadata.
    """
    os.makedirs(os.path.dirname(path), exist_ok=True)
    checkpoint = {
        "state_dict": model.state_dict(),
        "config": config,
        "input_dim": input_dim,
        "num_classes": num_classes,
        "metadata": extra_metadata or {}
    }
    torch.save(checkpoint, path)

def load_checkpoint(path: str, device: str = "cpu") -> Dict[str, Any]:
    """
    Loads PyTorch model checkpoint.
    """
    if not os.path.exists(path):
        raise FileNotFoundError(f"Checkpoint file not found: {path}")
    return torch.load(path, map_location=device)
