export const DEMO_OVERVIEW = {
  total_flows: 142850,
  known_attacks: 12430,
  unseen_rejected_attacks: 1845,
  normal_flows: 128575,
  analysis_runs: 18,
  last_updated: new Date().toISOString(),
};

export const DEMO_ATTACK_DISTRIBUTION = [
  { name: 'Normal Traffic', count: 128575, color: '#10B981', percentage: 90.0 },
  { name: 'DoS / DDoS', count: 7210, color: '#F43F5E', percentage: 5.0 },
  { name: 'Mirai Botnet', count: 3120, color: '#8B5CF6', percentage: 2.2 },
  { name: 'Reconnaissance', count: 2100, color: '#38BDF8', percentage: 1.5 },
  { name: 'Potentially Unfamiliar (Rejected)', count: 1845, color: '#F59E0B', percentage: 1.3 },
];

export const DEMO_DETECTION_TREND = [
  { date: 'Mon', normal: 18200, known_attacks: 1420, unseen_rejected: 210 },
  { date: 'Tue', normal: 19400, known_attacks: 1890, unseen_rejected: 310 },
  { date: 'Wed', normal: 17800, known_attacks: 1210, unseen_rejected: 180 },
  { date: 'Thu', normal: 21000, known_attacks: 2100, unseen_rejected: 420 },
  { date: 'Fri', normal: 18900, known_attacks: 1650, unseen_rejected: 240 },
  { date: 'Sat', normal: 16200, known_attacks: 2010, unseen_rejected: 285 },
  { date: 'Sun', normal: 17075, known_attacks: 2150, unseen_rejected: 200 },
];

export const DEMO_ANALYSES = [
  {
    analysis_id: 'anl-8f92a101',
    dataset_id: 'ds-iot-nsw-01.csv',
    created_at: new Date(Date.now() - 1000 * 60 * 25).toISOString(),
    status: 'Completed',
    total_flows: 25000,
    known_attacks: 1850,
    unseen_rejected: 320,
    normal_traffic: 22830,
    model_version: '1.0-Demo',
  },
  {
    analysis_id: 'anl-7e31b822',
    dataset_id: 'ds-botnet-capture-mar2025.csv',
    created_at: new Date(Date.now() - 1000 * 60 * 60 * 4).toISOString(),
    status: 'Completed',
    total_flows: 50000,
    known_attacks: 4200,
    unseen_rejected: 610,
    normal_traffic: 45190,
    model_version: '1.0-Demo',
  },
  {
    analysis_id: 'anl-4a11c099',
    dataset_id: 'ds-smart-home-telemetry.csv',
    created_at: new Date(Date.now() - 1000 * 60 * 60 * 24).toISOString(),
    status: 'Completed',
    total_flows: 15850,
    known_attacks: 120,
    unseen_rejected: 45,
    normal_traffic: 15685,
    model_version: 'v2.3-Softmax-Baseline',
  },
];

export const DEMO_DATASETS = [
  {
    dataset_id: 'ds-iot-nsw-01.csv',
    filename: 'ds-iot-nsw-01.csv',
    uploaded_at: new Date(Date.now() - 1000 * 60 * 60 * 2).toISOString(),
    row_count: 25000,
    col_count: 42,
    file_size: 4280000,
    status: 'Validated',
  },
  {
    dataset_id: 'ds-botnet-capture-mar2025.csv',
    filename: 'ds-botnet-capture-mar2025.csv',
    uploaded_at: new Date(Date.now() - 1000 * 60 * 60 * 12).toISOString(),
    row_count: 50000,
    col_count: 42,
    file_size: 8900000,
    status: 'Validated',
  },
  {
    dataset_id: 'ds-smart-home-telemetry.csv',
    filename: 'ds-smart-home-telemetry.csv',
    uploaded_at: new Date(Date.now() - 1000 * 60 * 60 * 48).toISOString(),
    row_count: 15850,
    col_count: 42,
    file_size: 2700000,
    status: 'Validated',
  },
];

export const DEMO_PREDICTIONS = Array.from({ length: 30 }, (_, index) => {
  const isRejected = index % 7 === 3;
  const isKnownAttack = !isRejected && index % 4 === 1;
  const attackTypes = ['DoS Slowloris', 'Mirai SYN Flood', 'Recon Scan', 'UDP Amplification'];
  
  return {
    flow_id: `FLW-2025-${1000 + index}`,
    src_ip: `192.168.1.${10 + (index % 50)}`,
    src_port: 40000 + (index * 13) % 20000,
    dst_ip: `10.0.0.${1 + (index % 10)}`,
    dst_port: index % 3 === 0 ? 80 : index % 3 === 1 ? 443 : 1883,
    protocol: index % 5 === 0 ? 'UDP' : 'TCP',
    bytes: Math.floor(Math.random() * 5000) + 120,
    packets: Math.floor(Math.random() * 40) + 2,
    prediction: isRejected
      ? 'REJECTED_UNSEEN'
      : isKnownAttack
      ? attackTypes[index % attackTypes.length]
      : 'Normal Traffic',
    status: isRejected ? 'Unseen / Rejected' : isKnownAttack ? 'Known Attack' : 'Normal',
    confidence: isRejected ? 0.32 + (index % 10) * 0.02 : 0.88 + (index % 10) * 0.01,
    rejection_reason: isRejected
      ? 'Demo mode: confidence below threshold (0.5135)'
      : null,
    timestamp: new Date(Date.now() - index * 1000 * 45).toISOString(),
  };
});

export const DEMO_MODELS = [
  {
    model_id: 'mdl-mlp-ae-demo-01',
    name: 'Demo MLP + Autoencoder Rejection (Synthetic Placeholder)',
    version: '1.0-Demo',
    description: 'Demo-only placeholder entry shown when VITE_DEMO_MODE=true. Not real CIC-IoT-2023 evaluation metrics.',
    status: 'Demo Placeholder',
    architecture: 'Demo MLP + Autoencoder Thresholding',
    metrics: null,
    confusion_matrix: null,
    is_genuine_model: false,
  },
];

export const DEMO_REPORTS = [
  {
    report_id: 'rpt-99182',
    analysis_id: 'anl-8f92a101',
    dataset_name: 'ds-iot-nsw-01.csv',
    model_version: '1.0-Demo',
    created_at: new Date(Date.now() - 1000 * 60 * 25).toISOString(),
    total_flows: 25000,
    anomalous_flows: 2170,
    unseen_attacks_count: 320,
    summary: 'High volume of TCP SYN floods detected alongside 320 flows rejected by open-set thresholds requiring isolation.',
  },
  {
    report_id: 'rpt-99181',
    analysis_id: 'anl-7e31b822',
    dataset_name: 'ds-botnet-capture-mar2025.csv',
    model_version: '1.0-Demo',
    created_at: new Date(Date.now() - 1000 * 60 * 60 * 4).toISOString(),
    total_flows: 50000,
    anomalous_flows: 4810,
    unseen_attacks_count: 610,
    summary: 'Mirai botnet cluster identified with correlated DDoS bursts. 610 flows rejected as unseen signature variants.',
  },
];
