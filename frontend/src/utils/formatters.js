export const formatNumber = (num) => {
  if (num === undefined || num === null || isNaN(num)) return 'N/A';
  return new Intl.NumberFormat('en-US').format(num);
};

export const formatPercent = (val) => {
  if (val === undefined || val === null || isNaN(val)) return 'N/A';
  // Check if val is between 0 and 1 or 0 and 100
  const number = val <= 1 ? val * 100 : val;
  return `${number.toFixed(1)}%`;
};

export const formatScore = (val) => {
  if (val === undefined || val === null || isNaN(val)) return 'N/A';
  return Number(val).toFixed(4);
};

export const formatDate = (dateString) => {
  if (!dateString) return 'N/A';
  try {
    const d = new Date(dateString);
    if (isNaN(d.getTime())) return dateString;
    return new Intl.DateTimeFormat('en-US', {
      month: 'short',
      day: 'numeric',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit',
    }).format(d);
  } catch {
    return dateString;
  }
};

export const truncateText = (str, maxLength = 24) => {
  if (!str) return '';
  return str.length > maxLength ? `${str.substring(0, maxLength)}...` : str;
};

export const formatBytes = (bytes, decimals = 2) => {
  if (bytes === 0) return '0 Bytes';
  if (!bytes) return '0 Bytes';
  const k = 1024;
  const dm = decimals < 0 ? 0 : decimals;
  const sizes = ['Bytes', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + ' ' + sizes[i];
};
