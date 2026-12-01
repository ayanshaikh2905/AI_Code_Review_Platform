import { CheckCircle2, CircleDashed, Loader2, XCircle } from 'lucide-react';
import type { Category, PRState, ReviewStatus, RiskLevel, Severity } from '../../services/types';
import { Badge, type Tone } from '../ui/primitives';

const severityTone: Record<Severity, Tone> = {
  critical: 'danger',
  high: 'warning',
  medium: 'info',
  low: 'neutral',
  info: 'neutral',
};

export function SeverityBadge({ severity }: { severity: Severity }) {
  return <Badge tone={severityTone[severity]}>{severity}</Badge>;
}

export function CategoryBadge({ category }: { category: Category }) {
  return <Badge tone="primary">{category}</Badge>;
}

const riskTone: Record<RiskLevel, Tone> = { low: 'success', medium: 'warning', high: 'danger', critical: 'danger' };

export function RiskBadge({ risk }: { risk: RiskLevel }) {
  return <Badge tone={riskTone[risk]}>{risk} risk</Badge>;
}

const prTone: Record<PRState, Tone> = { open: 'success', merged: 'primary', closed: 'neutral' };

export function PRStateBadge({ state }: { state: PRState }) {
  return <Badge tone={prTone[state]}>{state}</Badge>;
}

export function ReviewStatusBadge({ status }: { status: ReviewStatus }) {
  switch (status) {
    case 'completed':
      return (
        <Badge tone="success">
          <CheckCircle2 className="h-3 w-3" /> Completed
        </Badge>
      );
    case 'failed':
      return (
        <Badge tone="danger">
          <XCircle className="h-3 w-3" /> Failed
        </Badge>
      );
    case 'in_progress':
      return (
        <Badge tone="info">
          <Loader2 className="h-3 w-3 animate-spin" /> Reviewing
        </Badge>
      );
    default:
      return (
        <Badge tone="neutral">
          <CircleDashed className="h-3 w-3" /> Queued
        </Badge>
      );
  }
}
