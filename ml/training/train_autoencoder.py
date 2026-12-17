import time
import os
import torch
import torch.nn as nn
from torch.utils.data import TensorDataset, DataLoader
import numpy as np
from typing import Dict, Any

from ml.models.autoencoder import IoTFlowAutoencoder
from ml.training.early_stopping import EarlyStopping
from ml.training.checkpoint import save_checkpoint

def train_autoencoder_anomaly_model(
    X_train: np.ndarray,
    y_train: np.ndarray,
    X_val: np.ndarray,
    y_val: np.ndarray,
    config: Dict[str, Any],
    normal_class_idx: int = 0,
    checkpoint_path: str = "artifacts/checkpoints/autoencoder.pt"
) -> Dict[str, Any]:
    """
    Trains Autoencoder strictly on normal traffic features for anomaly detection.
    """
    device = torch.device(config.get("device", "cpu"))
    batch_size = config.get("batch_size", 256)
    epochs = config.get("epochs", 25)
    lr = config.get("learning_rate", 0.001)
    patience = config.get("early_stopping_patience", 5)
    
    # Filter strictly for normal traffic if specified
    if config.get("train_on_normal_only", True):
        train_mask = (y_train == normal_class_idx)
        val_mask = (y_val == normal_class_idx)
        X_train_ae = X_train[train_mask]
        X_val_ae = X_val[val_mask]
    else:
        X_train_ae = X_train
        X_val_ae = X_val
        
    if len(X_train_ae) == 0:
        raise ValueError(f"No samples found for normal class index {normal_class_idx} to train Autoencoder.")
        
    train_ds = TensorDataset(torch.tensor(X_train_ae, dtype=torch.float32))
    val_ds = TensorDataset(torch.tensor(X_val_ae, dtype=torch.float32))
    
    train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True)
    val_loader = DataLoader(val_ds, batch_size=batch_size, shuffle=False)
    
    input_dim = X_train.shape[1]
    
    model = IoTFlowAutoencoder(
        input_dim=input_dim,
        hidden_dims=config.get("hidden_dims", [64, 32]),
        latent_dim=config.get("latent_dim", 16),
        activation=config.get("activation", "relu")
    ).to(device)
    
    criterion = nn.MSELoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)
    early_stopping = EarlyStopping(patience=patience)
    
    history = {"train_loss": [], "val_loss": []}
    start_time = time.time()
    
    for epoch in range(1, epochs + 1):
        model.train()
        running_loss = 0.0
        for (bx,) in train_loader:
            bx = bx.to(device)
            optimizer.zero_grad()
            reconstructed = model(bx)
            loss = criterion(reconstructed, bx)
            loss.backward()
            optimizer.step()
            running_loss += loss.item() * len(bx)
            
        train_loss = running_loss / len(X_train_ae)
        
        # Validation
        model.eval()
        val_running_loss = 0.0
        with torch.no_grad():
            for (bx,) in val_loader:
                bx = bx.to(device)
                reconstructed = model(bx)
                loss = criterion(reconstructed, bx)
                val_running_loss += loss.item() * len(bx)
                
        val_loss = val_running_loss / len(X_val_ae)
        
        history["train_loss"].append(train_loss)
        history["val_loss"].append(val_loss)
        
        if early_stopping.step(val_loss, model):
            break
            
    early_stopping.restore_best_weights(model)
    training_duration = time.time() - start_time
    
    save_checkpoint(
        path=checkpoint_path,
        model=model,
        config=config,
        input_dim=input_dim,
        extra_metadata={"history": history, "training_duration_sec": training_duration}
    )
    
    return {
        "model": model,
        "history": history,
        "checkpoint_path": checkpoint_path,
        "training_duration": training_duration
    }
