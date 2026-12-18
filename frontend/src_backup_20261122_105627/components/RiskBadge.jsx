import React from 'react';
import { ShieldCheck, AlertTriangle, AlertCircle } from 'lucide-react';

export default function RiskBadge({ risk, size = 'md', showIcon = true }) {
  const norm = String(risk || '').toLowerCase();

  let colorClasses = 'bg-slate-100 text-slate-700 border-slate-300 dark:bg-slate-800 dark:text-slate-300 dark:border-slate-700';
  let label = risk || 'Unknown';
  let Icon = ShieldCheck;

  if (norm.includes('low') || norm.includes('good') || norm === '1') {
    colorClasses = 'bg-emerald-50 text-emerald-700 border-emerald-300 dark:bg-emerald-950/60 dark:text-emerald-400 dark:border-emerald-800';
    label = 'Low Risk';
    Icon = ShieldCheck;
  } else if (norm.includes('medium') || norm.includes('moderate')) {
    colorClasses = 'bg-amber-50 text-amber-700 border-amber-300 dark:bg-amber-950/60 dark:text-amber-400 dark:border-amber-800';
    label = 'Medium Risk';
    Icon = AlertTriangle;
  } else if (norm.includes('high') || norm.includes('bad') || norm === '2' || norm.includes('default')) {
    colorClasses = 'bg-rose-50 text-rose-700 border-rose-300 dark:bg-rose-950/60 dark:text-rose-400 dark:border-rose-800';
    label = 'High Risk';
    Icon = AlertCircle;
  }

  const sizeClasses = {
    sm: 'text-xs px-2 py-0.5 gap-1',
    md: 'text-sm px-2.5 py-1 gap-1.5',
    lg: 'text-base font-semibold px-4 py-1.5 gap-2',
  }[size] || 'text-sm px-2.5 py-1 gap-1.5';

  return (
    <span
      className={`inline-flex items-center font-medium rounded-full border shadow-sm transition-all duration-150 ${sizeClasses} ${colorClasses}`}
    >
      {showIcon && <Icon className={size === 'lg' ? 'w-5 h-5' : size === 'sm' ? 'w-3 h-3' : 'w-4 h-4'} />}
      <span>{label}</span>
    </span>
  );
}
