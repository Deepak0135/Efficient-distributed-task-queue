


import { AnimatePresence, motion } from "framer-motion";
import { COLUMN_META } from "../lib/constants";
import TaskCard from "./TaskCard";

export default function TaskColumn({ columnKey, tasks, count, onCardClick, extraHeader }) {
  const meta = COLUMN_META[columnKey];

  return (
    <div
      className={`flex min-h-0 flex-1 flex-col rounded-xl border ${meta.border} bg-slate-900/40 backdrop-blur`}
    >
      <div className="relative overflow-hidden rounded-t-xl px-4 py-3">
        <div
          className={`pointer-events-none absolute inset-x-0 top-0 h-16 bg-gradient-to-b ${meta.bar}`}
        />
        <div className="relative flex items-center justify-between">
          <h2 className={`text-sm font-semibold tracking-wide ${meta.accent}`}>
            {meta.title}
          </h2>
          <span className="rounded-md bg-slate-800/80 px-2 py-0.5 font-mono text-xs text-slate-300">
            {count}
          </span>
        </div>
        {extraHeader}
      </div>

      <div className="flex-1 space-y-2 overflow-y-auto px-3 pb-3">
        <AnimatePresence mode="popLayout" initial={false}>
          {tasks.map((task) => (
            <TaskCard
              key={task.id}
              task={task}
              column={columnKey}
              onClick={onCardClick}
            />
          ))}
        </AnimatePresence>

        {tasks.length === 0 && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="mt-8 text-center text-xs text-slate-600"
          >
            — empty —
          </motion.div>
        )}
      </div>
    </div>
  );
}


