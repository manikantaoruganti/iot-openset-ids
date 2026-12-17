import React from 'react';
import { Badge } from '../ui/Badge';

export const PredictionBadge = ({ status, prediction }) => {
  if (status === 'Unseen / Rejected' || prediction === 'REJECTED_UNSEEN') {
    return <Badge variant="warning">REJECTED (UNSEEN ATTACK)</Badge>;
  }

  if (status === 'Known Attack' || (prediction && prediction !== 'Normal Traffic')) {
    return <Badge variant="danger">{prediction || 'Known Attack'}</Badge>;
  }

  return <Badge variant="success">Normal Traffic</Badge>;
};
