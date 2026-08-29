

import { useState } from "react";
import {
  Send,
  Zap,
  FlaskConical,
  Skull,
  HeartPulse,
  Gauge,
  Layers,
  Timer,
} from "lucide-react";
import { api } from "../lib/api";
import { TASK_TYPES, PRIORITY_META } from "../lib/constants";

function Section({ icon: Icon, title, children }) {
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/40 p-3.5">
      <div className="mb-3 flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-400">
        <Icon className="h-3.5 w-3.5 text-neon-blue" />
        {title}
      </div>
      {children}
    </div>
  );
}

export default function Sidebar({ snapshot }) {
  const [type, setType] = useState("email");
  const [priority, setPriority] = useState(3);
  const [delay, setDelay] = useState(0);
  const [forceFail, setForceFail] = useState(false);
  const [errorRate, setErrorRate] = useState(0);
  const [busy, setBusy] = useState(false);

  const workers = snapshot?.workers || [];

  const enqueue = async () => {
    setBusy(true);
    try {
      await api.enqueue({
        type,
        priority: Number(priority),
        delay_sec: Number(delay),
        payload: forceFail ? { force_fail: true } : { note: "manual" },
      });
    } finally {
      setBusy(false);
    }
  };

  const burst = async (count) => {
    setBusy(true);
    try {
      await api.burst(count, { min_priority: 1, max_priority: 5, max_delay_sec: 3 });
    } finally {
      setBusy(false);
    }
  };

  const applyErrorRate = async (rate) => {
    setErrorRate(rate);
    await api.setErrorRate(rate);
  };

  const toggleWorker = async (w) => {
    if (w.killed) await api.reviveWorker(w.name);
    else await api.killWorker(w.name);
  };

  return (
    <aside className="flex w-full flex-col gap-3 overflow-y-auto border-r border-slate-800 bg-slate-950/50 p-3.5 xl:w-80">
      <div className="flex items-center gap-2 px-1 text-sm font-semibold text-slate-200">
        <Zap className="h-4 w-4 text-neon-blue" />
        Traffic Simulator
      </div>

      {/* Enqueue form */}
      <Section icon={Send} title="Enqueue Task">
        <div className="space-y-2.5">
          <label className="block text-[11px] text-slate-400">
            Type
            <select
              value={type}
              onChange={(e) => setType(e.target.value)}
              className="mt-1 w-full rounded-md border border-slate-700 bg-slate-800/70 px-2 py-1.5 text-sm text-slate-100 outline-none focus:border-neon-blue"
            >
              {TASK_TYPES.map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </select>
          </label>

          <label className="block text-[11px] text-slate-400">
            Priority: <span className="text-slate-200">{PRIORITY_META[priority].label}</span>
            <input
              type="range"
              min="1"
              max="5"
              value={priority}
              onChange={(e) => setPriority(Number(e.target.value))}
              className="mt-1 w-full accent-sky-400"
            />
          </label>

          <label className="block text-[11px] text-slate-400">
            Delay (seconds): <span className="text-slate-200">{delay}s</span>
            <input
              type="range"
              min="0"
              max="30"
              value={delay}
              onChange={(e) => setDelay(Number(e.target.value))}
              className="mt-1 w-full accent-violet-400"
            />
          </label>

          <label className="flex items-center gap-2 text-[11px] text-slate-400">
            <input
              type="checkbox"
              checked={forceFail}
              onChange={(e) => setForceFail(e.target.checked)}
              className="accent-rose-500"
            />
            Force this task to fail
          </label>

          <button
            onClick={enqueue}
            disabled={busy}
            className="mt-1 flex w-full items-center justify-center gap-2 rounded-md bg-neon-blue/90 px-3 py-2 text-sm font-semibold text-slate-950 shadow-glow transition hover:bg-neon-blue disabled:opacity-50"
          >
            <Send className="h-4 w-4" />
            Enqueue
          </button>
        </div>
      </Section>

      {/* Burst load */}
      <Section icon={Layers} title="Burst Load Test">
        <div className="grid grid-cols-2 gap-2">
          <button
            onClick={() => burst(10)}
            disabled={busy}
            className="flex items-center justify-center gap-1.5 rounded-md border border-sky-500/30 bg-sky-500/10 px-3 py-2 text-sm font-medium text-sky-300 hover:bg-sky-500/20 disabled:opacity-50"
          >
            <Zap className="h-3.5 w-3.5" /> +10
          </button>
          <button
            onClick={() => burst(50)}
            disabled={busy}
            className="flex items-center justify-center gap-1.5 rounded-md border border-violet-500/30 bg-violet-500/10 px-3 py-2 text-sm font-medium text-violet-300 hover:bg-violet-500/20 disabled:opacity-50"
          >
            <Zap className="h-3.5 w-3.5" /> +50
          </button>
        </div>
      </Section>

      {/* Chaos: error injection */}
      <Section icon={FlaskConical} title="Chaos // Error Injection">
        <div className="mb-2 flex items-center justify-between text-[11px] text-slate-400">
          <span className="inline-flex items-center gap-1.5">
            <Gauge className="h-3.5 w-3.5 text-rose-400" /> Failure rate
          </span>
          <span className="font-mono text-rose-300">
            {Math.round((snapshot?.metrics?.error_rate_injected ?? errorRate) * 100)}%
          </span>
        </div>
        <input
          type="range"
          min="0"
          max="1"
          step="0.05"
          value={snapshot?.metrics?.error_rate_injected ?? errorRate}
          onChange={(e) => applyErrorRate(Number(e.target.value))}
          className="w-full accent-rose-500"
        />
        <div className="mt-2 grid grid-cols-4 gap-1.5">
          {[0, 0.15, 0.3, 0.6].map((r) => (
            <button
              key={r}
              onClick={() => applyErrorRate(r)}
              className="rounded border border-slate-700 bg-slate-800/60 py-1 text-[11px] text-slate-300 hover:border-rose-500/40 hover:text-rose-300"
            >
              {Math.round(r * 100)}%
            </button>
          ))}
        </div>
      </Section>

      {/* Chaos: worker kills */}
      <Section icon={Skull} title="Chaos // Worker Control">
        <div className="space-y-2">
          {workers.map((w) => (
            <div
              key={w.name}
              className="flex items-center justify-between rounded-md border border-slate-800 bg-slate-800/40 px-2.5 py-1.5"
            >
              <span className="flex items-center gap-2 text-sm text-slate-200">
                <span
                  className={`h-2 w-2 rounded-full ${
                    w.killed ? "bg-rose-500" : w.alive ? "bg-emerald-400" : "bg-slate-500"
                  }`}
                />
                {w.name}
              </span>
              <button
                onClick={() => toggleWorker(w)}
                className={`inline-flex items-center gap-1 rounded px-2 py-1 text-[11px] font-medium ${
                  w.killed
                    ? "bg-emerald-500/15 text-emerald-300 hover:bg-emerald-500/25"
                    : "bg-rose-500/15 text-rose-300 hover:bg-rose-500/25"
                }`}
              >
                {w.killed ? (
                  <>
                    <HeartPulse className="h-3 w-3" /> Revive
                  </>
                ) : (
                  <>
                    <Skull className="h-3 w-3" /> Kill
                  </>
                )}
              </button>
            </div>
          ))}
          {workers.length === 0 && (
            <div className="text-center text-[11px] text-slate-600">
              <Timer className="mx-auto mb-1 h-4 w-4" /> awaiting worker heartbeats…
            </div>
          )}
        </div>
      </Section>
    </aside>
  );
}


