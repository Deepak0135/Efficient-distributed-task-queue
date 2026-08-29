
// Shared UI constants: priority palette, task-type icons, status accents.
import {
  Mail,
  Image,
  FileBarChart,
  Webhook,
  Database,
  CreditCard,
  Box,
} from "lucide-react";

export const PRIORITY_META = {
  1: { label: "Critical", color: "text-rose-400", ring: "ring-rose-500/40", dot: "bg-rose-500" },
  2: { label: "High", color: "text-amber-400", ring: "ring-amber-500/40", dot: "bg-amber-400" },
  3: { label: "Normal", color: "text-sky-400", ring: "ring-sky-500/40", dot: "bg-sky-400" },
  4: { label: "Medium", color: "text-cyan-300", ring: "ring-cyan-500/30", dot: "bg-cyan-400" },
  5: { label: "Low", color: "text-slate-400", ring: "ring-slate-500/30", dot: "bg-slate-400" },
};

export const TYPE_ICON = {
  email: Mail,
  image_resize: Image,
  report: FileBarChart,
  webhook: Webhook,
  etl: Database,
  payment: CreditCard,
};

export function typeIcon(type) {
  return TYPE_ICON[type] || Box;
}

export const TASK_TYPES = [
  "email",
  "image_resize",
  "report",
  "webhook",
  "etl",
  "payment",
];

export const COLUMN_META = {
  queued: {
    title: "Enqueued",
    accent: "text-sky-400",
    bar: "from-sky-500/60 to-sky-500/0",
    border: "border-sky-500/20",
  },
  processing: {
    title: "In-Flight Processing",
    accent: "text-violet-300",
    bar: "from-violet-500/60 to-violet-500/0",
    border: "border-violet-500/20",
  },
  completed: {
    title: "Completed",
    accent: "text-emerald-400",
    bar: "from-emerald-500/60 to-emerald-500/0",
    border: "border-emerald-500/20",
  },
  dlq: {
    title: "Dead-Letter Queue",
    accent: "text-rose-400",
    bar: "from-rose-500/60 to-rose-500/0",
    border: "border-rose-500/20",
  },
};
