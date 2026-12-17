import time
import os
import torch
import torch.nn as nn
from torch.utils.data import TensorDataset, DataLoader
import numpy as np
from typing import Dict, Any

from ml.models.mlp import IoTFlowMLP
from ml.training.early_stopping import EarlyStopping
from ml.training.checkpoint import save_checkpoint

def train_mlp_classifier(
    X_train: np.ndarray,
    y_train: np.ndarray,
    X_val: np.ndarray,
    y_val: np.ndarray,
    config: Dict[str, Any],
    checkpoint_path: str = "artifacts/checkpoints/mlp_classifier.pt"
) -> Dict[str, Any]:
    """
    Trains PyTorch MLP classifier on CPU/GPU with mini-batching, validation monitoring, and early stopping.
    """
    device = torch.device(config.get("device", "cpu"))
    batch_size = config.get("batch_size", 256)
    epochs = config.get("epochs", 20)
    lr = config.get("learning_rate", 0.001)
    weight_decay = config.get("weight_decay", 1e-4)
    patience = config.get("early_stopping_patience", 5)
    
    # Prepare DataLoaders
    train_ds = TensorDataset(torch.tensor(X_train, dtype=torch.float32), torch.tensor(y_train, dtype=torch.long))
    val_ds = TensorDataset(torch.tensor(X_val, dtype=torch.float32), torch.tensor(y_val, dtype=torch.long))
    
    train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True)
    val_loader = DataLoader(val_ds, batch_size=batch_size, shuffle=False)
    
    input_dim = X_train.shape[1]
    num_classes = len(np.unique(y_train))
    
    model = IoTFlowMLP(
        input_dim=input_dim,
        num_classes=num_classes,
        hidden_dims=config.get("hidden_dims", [128, 64, 32]),
        activation=config.get("activation", "relu"),
        dropout=config.get("dropout", 0.2),
        use_batch_norm=config.get("use_batch_norm", True)
    ).to(device)
    
    criterion = nn.CrossEntropyLoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=lr, weight_decay=weight_decay)
    early_stopping = EarlyStopping(patience=patience)
    
    history = {"train_loss": [], "val_loss": []}
    start_time = time.time()
    
    for epoch in range(1, epochs + 1):
        model.train()
        running_loss = 0.0
        for bx, by in train_loader:
            bx, by = bx.to(device), by.to(device)
            optimizer.zero_grad()
            logits = model(bx)
            loss = criterion(logits, by)
            loss.backward()
            optimizer.step()
            running_loss += loss.item() * len(bx)
            
        train_loss = running_loss / len(X_train)
        
        # Validation
        model.eval()
        val_running_loss = 0.0
        with torch.no_grad():
            for bx, by in val_loader:
                bx, by = bx.to(device), by.to(device)
                logits = model(bx)
                loss = criterion(logits, by)
                val_running_loss += loss.item() * len(bx)
                
        val_loss = val_running_loss / len(X_val)
        
        history["train_loss"].append(train_loss)
        history["val_loss"].append(val_loss)
        
        if early_stopping.step(val_loss, model):
            print(f"Early stopping triggered at epoch {epoch}")
            break
            
    early_stopping.restore_best_weights(model)
    training_duration = time.time() - start_time
    
    # Save checkpoint
    save_checkpoint(
        path=checkpoint_path,
        model=model,
        config=config,
        input_dim=input_dim,
        num_classes=num_classes,
        extra_metadata={"history": history, "training_duration_sec": training_duration}
    )
    
    return {
        "model": model,
        "history": history,
        "checkpoint_path": checkpoint_path,
        "training_duration": training_duration
    }
