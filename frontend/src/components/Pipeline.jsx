

import { RotateCcw } from "lucide-react";
import TaskColumn from "./TaskColumn";

export default function Pipeline({ snapshot, onCardClick, onReplayDlq, busyReplay }) {
  const cols = snapshot?.columns || {};
  const counts = snapshot?.counts || {};

  // Delayed (scheduled / backing-off) tasks share the Enqueued column.
  const enqueued = [...(cols.queued || []), ...(cols.delayed || [])];

  return (
    <div className="grid min-h-0 flex-1 grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-4">
      <TaskColumn
        columnKey="queued"
        tasks={enqueued}
        count={(counts.queued || 0) + (counts.delayed || 0)}
        onCardClick={onCardClick}
        extraHeader={
          counts.delayed > 0 ? (
            <div className="relative mt-1 text-[10px] font-mono text-amber-400/80">
              {counts.delayed} scheduled / backing-off
            </div>
          ) : null
        }
      />

      <TaskColumn
        columnKey="processing"
        tasks={cols.processing || []}
        count={counts.processing || 0}
        onCardClick={onCardClick}
      />

      <TaskColumn
        columnKey="completed"
        tasks={cols.completed || []}
        count={counts.completed || 0}
        onCardClick={onCardClick}
      />

      <TaskColumn
        columnKey="dlq"
        tasks={cols.dlq || []}
        count={counts.dlq || 0}
        onCardClick={onCardClick}
        extraHeader={
          <button
            onClick={onReplayDlq}
            disabled={busyReplay || (counts.dlq || 0) === 0}
            className="relative mt-2 inline-flex items-center gap-1.5 rounded-md border border-rose-500/30 bg-rose-500/10 px-2 py-1 text-[11px] font-medium text-rose-300 hover:bg-rose-500/20 disabled:cursor-not-allowed disabled:opacity-40"
          >
            <RotateCcw className={`h-3 w-3 ${busyReplay ? "animate-spin" : ""}`} />
            Replay all
          </button>
        }
      />
    </div>
  );
}
