import { CheckCircle2, AlertTriangle, HelpCircle, XCircle } from "lucide-react";

const CONFIG = {
  eligible: {
    label: "Eligible",
    className: "badge-eligible",
    Icon: CheckCircle2,
  },
  partially_eligible: {
    label: "Partially Eligible",
    className: "badge-partial",
    Icon: AlertTriangle,
  },
  needs_review: {
    label: "Needs Review",
    className: "badge-review",
    Icon: HelpCircle,
  },
  not_eligible: {
    label: "Not Eligible",
    className: "badge-ineligible",
    Icon: XCircle,
  },
};

export function StatusBadge({ status, extra }) {
  const cfg = CONFIG[status] || CONFIG.needs_review;
  const Icon = cfg.Icon;
  return (
    <span className={`badge ${cfg.className}`}>
      <Icon size={13} />
      {cfg.label}
      {extra ? ` • ${extra}` : ""}
    </span>
  );
}
