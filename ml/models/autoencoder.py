import torch
import torch.nn as nn
from ml.models.common import get_activation, init_weights

class IoTFlowAutoencoder(nn.Module):
    """
    PyTorch Feed-Forward Autoencoder for network flow anomaly scoring via reconstruction error.
    """
    def __init__(
        self,
        input_dim: int,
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
        """
        Computes Mean Squared Error (MSE) per individual flow sample.
        """
        reconstructed = self.forward(x)
        mse_per_sample = torch.mean((x - reconstructed) ** 2, dim=1)
        return mse_per_sample
