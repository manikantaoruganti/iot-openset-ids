from typing import Dict, Any
from ml.models.baseline import BaselineRandomForest
from ml.models.mlp import IoTFlowMLP
from ml.models.autoencoder import IoTFlowAutoencoder

def create_model(model_type: str, input_dim: int, num_classes: int, config: Dict[str, Any]):
    """
    Factory function to instantiate models based on configuration.
    """
    model_type = model_type.lower()
    
    if model_type == "baseline" or model_type == "random_forest":
        return BaselineRandomForest(
            n_estimators=config.get("n_estimators", 100),
            max_depth=config.get("max_depth", 15),
            random_state=config.get("random_state", 42)
        )
    elif model_type == "mlp":
        return IoTFlowMLP(
            input_dim=input_dim,
            num_classes=num_classes,
            hidden_dims=config.get("hidden_dims", [128, 64, 32]),
            activation=config.get("activation", "relu"),
            dropout=config.get("dropout", 0.2),
            use_batch_norm=config.get("use_batch_norm", True)
        )
    elif model_type == "autoencoder":
        return IoTFlowAutoencoder(
            input_dim=input_dim,
            hidden_dims=config.get("hidden_dims", [64, 32]),
            latent_dim=config.get("latent_dim", 16),
            activation=config.get("activation", "relu")
        )
    else:
        raise ValueError(f"Unknown model type: {model_type}")
