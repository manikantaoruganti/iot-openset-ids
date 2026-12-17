import torch
import torch.nn as nn

def get_activation(activation_name: str) -> nn.Module:
    """Returns requested PyTorch activation module."""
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
    """Xavier / Kaiming weight initialization for deep networks."""
    if isinstance(m, nn.Linear):
        nn.init.kaiming_uniform_(m.weight, nonlinearity='relu')
        if m.bias is not None:
            nn.init.zeros_(m.bias)
