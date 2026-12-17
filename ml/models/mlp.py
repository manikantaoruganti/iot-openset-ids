import torch
import torch.nn as nn

from ml.models.common import get_activation, init_weights

class IoTFlowMLP(nn.Module):
    """
    Configurable PyTorch Deep MLP Classifier for network flow features.
    Outputs raw unnormalized logits for known classes.
    """
    def __init__(
        self,
        input_dim: int,
        num_classes: int,
        hidden_dims: list = [128, 64, 32],
        activation: str = "relu",
        dropout: float = 0.2,
        use_batch_norm: bool = True
    ):
        super().__init__()
        self.input_dim = input_dim
        self.num_classes = num_classes
        self.hidden_dims = hidden_dims
        
        layers = []
        in_dim = input_dim
        
        for h_dim in hidden_dims:
            layers.append(nn.Linear(in_dim, h_dim))
            if use_batch_norm:
                layers.append(nn.BatchNorm1d(h_dim))
            layers.append(get_activation(activation))
            if dropout > 0.0:
                layers.append(nn.Dropout(p=dropout))
            in_dim = h_dim
            
        layers.append(nn.Linear(in_dim, num_classes))
        self.network = nn.Sequential(*layers)
        self.apply(init_weights)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.network(x)
