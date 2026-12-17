export const API_BASE_URL = import.meta.env.VITE_API_URL || import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000';
export const IS_DEMO_MODE = import.meta.env.VITE_DEMO_MODE === 'true';

export const ATTACK_CATEGORIES = {
  NORMAL: 'Normal',
  BENIGN: 'Normal Traffic',
  DOS: 'DoS / DDoS',
  MIRAI: 'Mirai Botnet',
  RECONNAISSANCE: 'Reconnaissance / PortScan',
  SPOOFING: 'ARP Spoofing',
  UNSEEN_REJECTED: 'Potentially Unfamiliar Attack (Rejected)',
};

export const TRAFFIC_STATUS = {
  NORMAL: 'Normal',
  KNOWN_ATTACK: 'Known Attack',
  REJECTED: 'Unseen / Rejected',
};

export const MODEL_STATUS = {
  ACTIVE: 'Active',
  TRAINING: 'Training',
  INACTIVE: 'Inactive',
  EVALUATED: 'Evaluated',
};

export const MAX_FILE_SIZE_MB = 500;
export const SUPPORTED_FILE_EXTENSIONS = ['.csv'];
