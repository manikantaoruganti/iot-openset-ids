export const parseCsvHeader = async (file) => {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = (e) => {
      try {
        const text = e.target.result;
        const lines = text.split(/\r\n|\n/);
        if (lines.length === 0 || !lines[0].trim()) {
          resolve({ valid: false, error: 'CSV file appears to be empty' });
          return;
        }

        const headers = lines[0].split(',').map((h) => h.trim().replace(/^"|"$/g, ''));
        const previewRows = lines
          .slice(1, 6)
          .filter((line) => line.trim().length > 0)
          .map((line) => line.split(',').map((cell) => cell.trim().replace(/^"|"$/g, '')));

        // Count approximate rows
        const totalRowsEstimate = lines.filter((l) => l.trim().length > 0).length - 1;

        // Check for empty cells in preview
        let missingValuesCount = 0;
        lines.slice(1, 100).forEach((line) => {
          if (!line.trim()) return;
          const cols = line.split(',');
          cols.forEach((col) => {
            if (col.trim() === '' || col.trim() === 'NaN' || col.trim() === 'null') {
              missingValuesCount++;
            }
          });
        });

        resolve({
          valid: true,
          headers,
          rowCount: totalRowsEstimate,
          columnCount: headers.length,
          previewRows,
          missingValuesCount,
          fileName: file.name,
          fileSize: file.size,
        });
      } catch (err) {
        reject(err);
      }
    };
    reader.onerror = () => reject(new Error('Failed to read file'));
    reader.readAsText(file.slice(0, 1024 * 500)); // Read first 500KB
  });
};
