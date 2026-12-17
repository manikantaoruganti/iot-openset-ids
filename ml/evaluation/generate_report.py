import os
import json
from datetime import datetime
from typing import Dict, Any

def generate_research_experiment_report(
    known_metrics: Dict[str, Any],
    rejection_metrics: Dict[str, Any],
    metadata: Dict[str, Any],
    output_path: str = "experiments/metrics/experiment_report.json"
) -> Dict[str, Any]:
    """
    Compiles detailed research experiment report and saves machine-readable JSON.
    """
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    report = {
        "title": "IoT Sentinel AI Research Experiment Report",
        "timestamp": datetime.now().isoformat(),
        "known_class_evaluation": known_metrics,
        "unknown_attack_rejection_evaluation": rejection_metrics,
        "dataset_metadata": metadata
    }
    
    with open(output_path, "w") as f:
        json.dump(report, f, indent=2)
        
    return report
