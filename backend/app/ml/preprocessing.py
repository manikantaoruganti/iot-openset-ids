import logging
import pickle
from typing import Optional, Dict, Any, List

import pandas as pd
import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin

logger = logging.getLogger(__name__)

class Preprocessor:
    """
    Handles feature preprocessing for ML models.
    This class should encapsulate fitted transformers (like scalers)
    and provide methods for transforming data.
    """
    def __init__(self, scaler: Optional[BaseEstimator] = None, feature_order: Optional[List[str]] = None):
        """
        Initializes the preprocessor.
        Args:
            scaler: A fitted scikit-learn scaler (e.g., StandardScaler, MinMaxScaler).
            feature_order: A list of feature names in the exact order expected by the model.
        """
        self.scaler = scaler
        self.feature_order = feature_order
        self._fitted = scaler is not None and hasattr(scaler, 'transform')

    def is_fitted(self) -> bool:
        """Checks if the preprocessor has been fitted."""
        return self._fitted

    def transform(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        Transforms the input DataFrame using the fitted scaler and ensures correct feature order.
        """
        if not self._fitted:
            raise RuntimeError("Preprocessor is not fitted. Call fit() or load a fitted preprocessor.")

        df = data.copy()

        # 1. Ensure correct feature order
        if self.feature_order:
            try:
                # Select only the required features and reorder them
                df = df[self.feature_order]
            except KeyError as e:
                missing_cols = set(self.feature_order) - set(df.columns)
                raise ValueError(f"Input data is missing required features: {missing_cols}") from e
            except Exception as e:
                raise ValueError(f"Error reordering features: {e}") from e
        else:
            logger.warning("No feature order specified. Using original column order.")

        # 2. Apply scaling
        if self.scaler:
            try:
                # Convert DataFrame to numpy array for scaling
                scaled_data_np = self.scaler.transform(df.values)
                # Convert back to DataFrame, preserving column names and index
                df_scaled = pd.DataFrame(scaled_data_np, index=df.index, columns=df.columns)
                df = df_scaled
            except Exception as e:
                logger.error(f"Error applying scaler transform: {e}")
                raise RuntimeError(f"Failed to apply scaling: {e}") from e
        
        # 3. Handle missing values if necessary (e.g., imputation)
        # This logic depends on how missing values were handled during training.
        # If the scaler expects no NaNs, imputation should happen before scaling.
        # For now, assume NaNs are handled or the scaler can manage them.
        # Example: df.fillna(0, inplace=True) # Simple imputation

        return df

    def save(self, filepath: str):
        """Saves the preprocessor (scaler and feature order) to a file."""
        try:
            with open(filepath, "wb") as f:
                pickle.dump(self, f)
            logger.info(f"Preprocessor saved to {filepath}")
        except Exception as e:
            logger.error(f"Failed to save preprocessor to {filepath}: {e}")
            raise

    @classmethod
    def load(cls, filepath: str) -> 'Preprocessor':
        """Loads a preprocessor from a file."""
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"Preprocessor file not found at {filepath}")
        try:
            with open(filepath, "rb") as f:
                preprocessor = pickle.load(f)
                if not isinstance(preprocessor, Preprocessor):
                    raise TypeError("Loaded object is not a Preprocessor instance.")
                logger.info(f"Preprocessor loaded from {filepath}")
                return preprocessor
        except Exception as e:
            logger.error(f"Failed to load preprocessor from {filepath}: {e}")
            raise

# Example usage (within a training script, not here):
# scaler = StandardScaler()
# # Fit scaler on training data...
# feature_order = ['feature1', 'feature2', ...]
# preprocessor = Preprocessor(scaler=scaler, feature_order=feature_order)
# preprocessor.save("path/to/preprocessor.pkl")

# Example loading (in inference):
# loaded_preprocessor = Preprocessor.load("path/to/preprocessor.pkl")
# transformed_data = loaded_preprocessor.transform(input_df)
