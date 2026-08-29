


import { motion } from "framer-motion";
import { Clock, RefreshCw, AlertTriangle, Cpu } from "lucide-react";
import { PRIORITY_META, typeIcon } from "../lib/constants";

export default function TaskCard({ task, column, onClick }) {
  const Icon = typeIcon(task.type);
  const pr = PRIORITY_META[task.priority] || PRIORITY_META[3];

  return (
    <motion.button
      layout
      layoutId={`card-${task.id}`}
      initial={{ opacity: 0, y: 8, scale: 0.97 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      exit={{ opacity: 0, scale: 0.9 }}
      transition={{ type: "spring", stiffness: 380, damping: 30 }}
      onClick={() => onClick(task)}
      className={`group w-full text-left rounded-lg border border-slate-700/60 bg-slate-800/40 px-3 py-2.5 ring-1 ring-inset ${pr.ring} hover:border-slate-500 hover:bg-slate-800/70 transition-colors`}
    >
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2 min-w-0">
          <span className={`h-2 w-2 rounded-full ${pr.dot}`} />
          <Icon className="h-3.5 w-3.5 text-slate-300 shrink-0" />
          <span className="truncate text-[13px] font-medium text-slate-100">
            {task.type}
          </span>
        </div>
        <span className={`text-[10px] font-mono ${pr.color}`}>P{task.priority}</span>
      </div>

      <div className="mt-1.5 flex items-center gap-2 text-[10px] font-mono text-slate-500">
        <span className="truncate">{task.id.slice(0, 10)}</span>

        {column === "processing" && task.worker && (
          <span className="ml-auto inline-flex items-center gap-1 rounded bg-violet-500/15 px-1.5 py-0.5 text-violet-300">
            <Cpu className="h-3 w-3" />
            {task.worker}
          </span>
        )}

        {column === "completed" && task.latency_ms != null && (
          <span className="ml-auto inline-flex items-center gap-1 text-emerald-400">
            <Clock className="h-3 w-3" />
            {task.latency_ms}ms
          </span>
        )}

        {task.attempts > 0 && column !== "completed" && (
          <span className="ml-auto inline-flex items-center gap-1 text-amber-400">
            <RefreshCw className="h-3 w-3" />
            {task.attempts}/{task.max_retries}
          </span>
        )}

        {column === "dlq" && (
          <span className="ml-auto inline-flex items-center gap-1 text-rose-400">
            <AlertTriangle className="h-3 w-3" />
            failed
          </span>
        )}
      </div>
    </motion.button>
  );
}
