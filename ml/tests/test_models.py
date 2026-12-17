import torch
import numpy as np
from ml.models.mlp import IoTFlowMLP
from ml.models.autoencoder import IoTFlowAutoencoder
from ml.models.baseline import BaselineRandomForest

def test_mlp_forward_pass():
    model = IoTFlowMLP(input_dim=10, num_classes=3, hidden_dims=[16, 8])
    x = torch.randn(4, 10)
    out = model(x)
    assert out.shape == (4, 3)

def test_autoencoder_reconstruction():
    model = IoTFlowAutoencoder(input_dim=10, hidden_dims=[8], latent_dim=4)
    x = torch.randn(4, 10)
    recon = model(x)
    assert recon.shape == (4, 10)
    errors = model.compute_reconstruction_error(x)
    assert errors.shape == (4,)

def test_baseline_rf_fit_predict():
    rf = BaselineRandomForest(n_estimators=10, max_depth=3)
    X = np.random.randn(20, 5)
    y = np.random.randint(0, 2, size=20)
    rf.fit(X, y)
    preds = rf.predict(X)
    assert len(preds) == 20
