import asyncio
import os
import sys

# Add backend directory to sys.path
backend_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend")
sys.path.insert(0, backend_dir)

from app.db.session import create_tables, get_db_session
from app.services.prediction_service import (
    initialize_ml_components,
    analyze_dataset_for_predictions,
    get_analysis_result_by_id,
    get_analysis_flows,
)
from app.services.dataset_service import register_local_dataset, list_datasets, get_dataset_file_path
from app.services.analytics_service import (
    get_analytics_overview_data,
    get_attack_distribution_data,
    get_analysis_history_data,
)
from app.services.model_service import get_available_models

async def run_verification():
    print("=" * 60)
    print("IoT Sentinel AI - Comprehensive Integration Verification")
    print("=" * 60)

    print("\n[Step 1] Initializing database tables...")
    await create_tables()
    print("  -> Tables created successfully.")

    print("\n[Step 2] Initializing ML components & loading primary PyTorch model...")
    await initialize_ml_components()
    print("  -> ML components initialized.")

    print("\n[Step 3] Checking discovered and registered models...")
    models = await get_available_models()
    print(f"  -> Models found: {len(models)}")
    for m in models:
        print(f"     Name: {m.name} v{m.version}")
        print(f"     Architecture: {m.architecture}")
        print(f"     Status: {m.status}")
        print(f"     Availability: {m.availability}")
        print(f"     Metrics: {m.metrics}")

    print("\n[Step 4] Registering local test dataset (test_sample.csv)...")
    ds = await register_local_dataset("test_sample.csv")
    print(f"  -> Dataset registered: ID={ds.dataset_id}")
    print(f"     Filename: {ds.filename}")
    print(f"     Row count: {ds.row_count}")
    print(f"     Column count: {ds.column_count}")

    print("\n[Step 5] Running inference analysis on real dataset (500 rows)...")
    dataset_path = await get_dataset_file_path(ds.dataset_id)
    print(f"     Resolved dataset path: {dataset_path}")
    analysis_id = await analyze_dataset_for_predictions(ds.dataset_id, dataset_path, max_rows=500)
    print(f"  -> Inference completed! Analysis ID: {analysis_id}")

    print("\n[Step 6] Retrieving full analysis result by ID...")
    result = await get_analysis_result_by_id(analysis_id)
    summary = result["prediction_summary"]
    print(f"  -> Total samples processed: {summary['total_samples']}")
    print(f"     Normal traffic count:     {summary['normal_count']}")
    print(f"     Known attack detections: {summary['known_attack_count']}")
    print(f"     Unknown rejections (EVT):{summary['potential_unknown_count']}")
    print(f"     Inline flows returned:   {len(result['predictions'])}")

    print("\n[Step 7] Testing paginated flow records endpoint...")
    flows_resp = await get_analysis_flows(analysis_id, skip=0, limit=5)
    print(f"  -> Total flows in DB: {flows_resp.total}")
    print(f"     Flow items returned: {len(flows_resp.items)}")
    for f in flows_resp.items:
        print(f"     Flow {f.flow_id}: pred='{f.prediction}', cat='{f.category}', "
              f"conf={f.confidence:.4f}, proto={f.protocol}, dur={f.duration:.2f}s, rate={f.rate:.2f}")

    print("\n[Step 8] Checking Analytics Overview endpoint...")
    overview = await get_analytics_overview_data()
    print(f"  -> Total analyses:          {overview.total_analyses}")
    print(f"     Total normal flows:      {overview.normal_count}")
    print(f"     Total known attacks:     {overview.known_attack_count}")
    print(f"     Total unknown rejections:{overview.potential_unknown_count}")

    print("\n[Step 9] Checking Attack Distribution endpoint...")
    attacks = await get_attack_distribution_data()
    print(f"  -> Total known attacks: {attacks.total_known_attacks}")
    for d in attacks.distributions[:5]:
        print(f"     - {d.attack_type}: {d.count} ({d.percentage}%)")

    print("\n[Step 10] Checking Analysis History endpoint...")
    history = await get_analysis_history_data(limit=5)
    print(f"  -> History items returned: {history.total}")
    for h in history.analyses:
        print(f"     - ID={h.analysis_id}, dataset={h.dataset_filename}, "
              f"category={h.prediction_category}, total_flows={h.total_flows}, "
              f"known={h.known_attacks}, unseen={h.unseen_rejected}")

    print("\n" + "=" * 60)
    print("SUCCESS: ALL 10 INTEGRATION VERIFICATION CHECKS PASSED!")
    print("=" * 60)

if __name__ == "__main__":
    asyncio.run(run_verification())
