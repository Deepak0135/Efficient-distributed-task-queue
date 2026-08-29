



import { AnimatePresence, motion } from "framer-motion";
import {
  X,
  Fingerprint,
  Clock,
  Cpu,
  Layers,
  AlertTriangle,
  RefreshCw,
  Copy,
} from "lucide-react";
import { PRIORITY_META, typeIcon } from "../lib/constants";

function Row({ icon: Icon, label, children }) {
  return (
    <div className="flex items-start gap-3 border-b border-slate-800/70 py-2.5">
      <Icon className="mt-0.5 h-4 w-4 shrink-0 text-slate-500" />
      <div className="min-w-0 flex-1">
        <div className="text-[10px] uppercase tracking-wider text-slate-500">
          {label}
        </div>
        <div className="mt-0.5 break-words font-mono text-sm text-slate-200">
          {children}
        </div>
      </div>
    </div>
  );
}

function fmtTime(ms) {
  if (!ms) return "—";
  return new Date(ms).toLocaleTimeString([], {
    hour12: false,
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
}

export default function TaskDrawer({ task, onClose }) {
  return (
    <AnimatePresence>
      {task && (
        <>
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={onClose}
            className="fixed inset-0 z-40 bg-slate-950/70 backdrop-blur-sm"
          />
          <motion.aside
            initial={{ x: "100%" }}
            animate={{ x: 0 }}
            exit={{ x: "100%" }}
            transition={{ type: "spring", stiffness: 320, damping: 34 }}
            className="fixed right-0 top-0 z-50 flex h-full w-full max-w-md flex-col border-l border-slate-800 bg-slate-950/95 shadow-2xl"
          >
            <DrawerBody task={task} onClose={onClose} />
          </motion.aside>
        </>
      )}
    </AnimatePresence>
  );
}

function DrawerBody({ task, onClose }) {
  const Icon = typeIcon(task.type);
  const pr = PRIORITY_META[task.priority] || PRIORITY_META[3];

  return (
    <>
      <div className="flex items-center justify-between border-b border-slate-800 px-5 py-4">
        <div className="flex items-center gap-2.5">
          <Icon className="h-5 w-5 text-neon-blue" />
          <div>
            <div className="text-sm font-semibold text-slate-100">{task.type}</div>
            <div className={`text-[11px] ${pr.color}`}>
              Priority {task.priority} · {pr.label}
            </div>
          </div>
        </div>
        <button
          onClick={onClose}
          className="rounded-md p-1.5 text-slate-400 hover:bg-slate-800 hover:text-slate-200"
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      <div className="flex-1 overflow-y-auto px-5 py-3">
        <Row icon={Fingerprint} label="Task UUID">
          <div className="flex items-center gap-2">
            <span className="truncate">{task.id}</span>
            <button
              onClick={() => navigator.clipboard?.writeText(task.id)}
              className="text-slate-500 hover:text-neon-blue"
              title="Copy UUID"
            >
              <Copy className="h-3.5 w-3.5" />
            </button>
          </div>
        </Row>

        <Row icon={Layers} label="Status">
          <span className="uppercase">{task.status}</span>
        </Row>

        <Row icon={Cpu} label="Worker">
          {task.worker || "—"}
        </Row>

        <Row icon={Clock} label="Execution Latency">
          {task.latency_ms != null ? `${task.latency_ms} ms` : "—"}
        </Row>

        <Row icon={RefreshCw} label="Attempts">
          {task.attempts} / {task.max_retries}
        </Row>

        <div className="grid grid-cols-2 gap-3 py-2.5">
          <div>
            <div className="text-[10px] uppercase tracking-wider text-slate-500">
              Created
            </div>
            <div className="font-mono text-xs text-slate-300">
              {fmtTime(task.created_at)}
            </div>
          </div>
          <div>
            <div className="text-[10px] uppercase tracking-wider text-slate-500">
              Finished
            </div>
            <div className="font-mono text-xs text-slate-300">
              {fmtTime(task.finished_at)}
            </div>
          </div>
        </div>

        {/* Payload */}
        <div className="mt-2">
          <div className="mb-1 text-[10px] uppercase tracking-wider text-slate-500">
            Payload
          </div>
          <pre className="overflow-x-auto rounded-lg border border-slate-800 bg-slate-900/70 p-3 text-[11px] text-slate-300">
            {JSON.stringify(task.payload ?? {}, null, 2)}
          </pre>
        </div>

        {/* Latest error */}
        {task.error && (
          <div className="mt-4">
            <div className="mb-1 flex items-center gap-1.5 text-[10px] uppercase tracking-wider text-rose-400">
              <AlertTriangle className="h-3.5 w-3.5" /> Error Trace
            </div>
            <pre className="max-h-40 overflow-auto rounded-lg border border-rose-500/20 bg-rose-500/5 p-3 text-[11px] text-rose-200">
              {task.trace || task.error}
            </pre>
          </div>
        )}

        {/* Retry log */}
        {task.retry_log?.length > 0 && (
          <div className="mt-4">
            <div className="mb-2 text-[10px] uppercase tracking-wider text-amber-400">
              Retry Log ({task.retry_log.length})
            </div>
            <div className="space-y-2">
              {task.retry_log.map((r, i) => (
                <div
                  key={i}
                  className="rounded-lg border border-amber-500/20 bg-amber-500/5 p-2.5"
                >
                  <div className="flex items-center justify-between text-[11px] text-amber-300">
                    <span>Attempt #{r.attempt}</span>
                    <span className="font-mono text-slate-400">
                      {fmtTime(r.at)} · {r.worker}
                    </span>
                  </div>
                  <div className="mt-1 break-words font-mono text-[11px] text-slate-300">
                    {r.error}
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </>
  );
}

