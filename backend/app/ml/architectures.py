import torch
import torch.nn as nn

def get_activation(activation_name: str) -> nn.Module:
    name = activation_name.lower()
    if name == "relu":
        return nn.ReLU()
    elif name == "leaky_relu":
        return nn.LeakyReLU(0.2)
    elif name == "gelu":
        return nn.GELU()
    elif name == "tanh":
        return nn.Tanh()
    else:
        return nn.ReLU()

def init_weights(m: nn.Module):
    if isinstance(m, nn.Linear):
        nn.init.kaiming_uniform_(m.weight, nonlinearity='relu')
        if m.bias is not None:
            nn.init.zeros_(m.bias)

class IoTFlowMLP(nn.Module):
    """
    PyTorch Deep MLP Classifier for network flow features.
    Outputs raw unnormalized logits for known classes.
    """
    def __init__(
        self,
        input_dim: int = 46,
        num_classes: int = 31,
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

class IoTFlowAutoencoder(nn.Module):
    """
    PyTorch Feed-Forward Autoencoder for network flow anomaly scoring via reconstruction error.
    """
    def __init__(
        self,
        input_dim: int = 46,
        hidden_dims: list = [64, 32],
        latent_dim: int = 16,
        activation: str = "relu"
    ):
        super().__init__()
        self.input_dim = input_dim
        
        # Encoder
        encoder_layers = []
        in_dim = input_dim
        for h_dim in hidden_dims:
            encoder_layers.append(nn.Linear(in_dim, h_dim))
            encoder_layers.append(get_activation(activation))
            in_dim = h_dim
        encoder_layers.append(nn.Linear(in_dim, latent_dim))
        self.encoder = nn.Sequential(*encoder_layers)
        
        # Decoder
        decoder_layers = []
        in_dim = latent_dim
        for h_dim in reversed(hidden_dims):
            decoder_layers.append(nn.Linear(in_dim, h_dim))
            decoder_layers.append(get_activation(activation))
            in_dim = h_dim
        decoder_layers.append(nn.Linear(in_dim, input_dim))
        self.decoder = nn.Sequential(*decoder_layers)
        
        self.apply(init_weights)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        latent = self.encoder(x)
        reconstructed = self.decoder(latent)
        return reconstructed

    def compute_reconstruction_error(self, x: torch.Tensor) -> torch.Tensor:
        reconstructed = self.forward(x)
        mse_per_sample = torch.mean((x - reconstructed) ** 2, dim=1)
        return mse_per_sample
