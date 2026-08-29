

import { motion } from "framer-motion";
import {
  Activity,
  Cpu,
  CheckCircle2,
  Percent,
  Zap,
  Radio,
  Skull,
} from "lucide-react";

function Stat({ icon: Icon, label, value, accent }) {
  return (
    <div className="flex items-center gap-3 rounded-lg border border-slate-700/50 bg-slate-900/50 px-3.5 py-2">
      <Icon className={`h-4 w-4 ${accent}`} />
      <div className="leading-tight">
        <div className="font-mono text-lg font-semibold text-slate-100">{value}</div>
        <div className="text-[10px] uppercase tracking-wider text-slate-500">
          {label}
        </div>
      </div>
    </div>
  );
}

function WorkerBadge({ worker }) {
  const state = worker.killed
    ? { color: "bg-rose-500/15 text-rose-300 border-rose-500/30", Icon: Skull }
    : worker.alive
    ? { color: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30", Icon: Cpu }
    : { color: "bg-slate-700/40 text-slate-400 border-slate-600/40", Icon: Cpu };
  const { Icon } = state;
  return (
    <div
      className={`inline-flex items-center gap-1.5 rounded-md border px-2 py-1 text-[11px] font-medium ${state.color}`}
    >
      <span className="relative flex h-2 w-2">
        {worker.alive && !worker.killed && (
          <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-400 opacity-60" />
        )}
        <span
          className={`relative inline-flex h-2 w-2 rounded-full ${
            worker.killed ? "bg-rose-500" : worker.alive ? "bg-emerald-400" : "bg-slate-500"
          }`}
        />
      </span>
      <Icon className="h-3 w-3" />
      {worker.name}
    </div>
  );
}

export default function TopBar({ snapshot, connected }) {
  const m = snapshot?.metrics || {};
  const workers = snapshot?.workers || [];

  return (
    <header className="flex flex-col gap-3 border-b border-slate-800 bg-slate-950/60 px-5 py-3 backdrop-blur xl:flex-row xl:items-center xl:justify-between">
      <div className="flex items-center gap-3">
        <div className="relative">
          <Zap className="h-6 w-6 text-neon-blue" />
        </div>
        <div>
          <h1 className="text-base font-bold tracking-tight text-slate-100">
            DTQ<span className="text-neon-blue"> // </span>Task Queue Visualizer
          </h1>
          <div className="flex items-center gap-1.5 text-[11px] text-slate-500">
            <Radio
              className={`h-3 w-3 ${connected ? "text-emerald-400" : "text-rose-400"}`}
            />
            <span>{connected ? "live stream connected" : "reconnecting…"}</span>
          </div>
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-2">
        <Stat
          icon={Activity}
          label="Tasks / sec"
          value={(m.tasks_per_sec ?? 0).toFixed(0)}
          accent="text-neon-blue"
        />
        <Stat
          icon={Cpu}
          label="Active Workers"
          value={m.active_workers ?? 0}
          accent="text-violet-300"
        />
        <Stat
          icon={CheckCircle2}
          label="Total Processed"
          value={m.total_processed ?? 0}
          accent="text-emerald-400"
        />
        <Stat
          icon={Percent}
          label="Error Rate"
          value={`${m.error_rate_pct ?? 0}%`}
          accent="text-rose-400"
        />
      </div>

      <motion.div layout className="flex flex-wrap items-center gap-2">
        {workers.map((w) => (
          <WorkerBadge key={w.name} worker={w} />
        ))}
      </motion.div>
    </header>
  );
}




