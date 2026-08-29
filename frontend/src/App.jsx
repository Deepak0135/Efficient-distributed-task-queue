
import { useCallback, useEffect, useMemo, useState } from "react";
import { useLiveStream } from "./hooks/useLiveStream";
import { api } from "./lib/api";
import TopBar from "./components/TopBar";
import Sidebar from "./components/Sidebar";
import Pipeline from "./components/Pipeline";
import TaskDrawer from "./components/TaskDrawer";
import './index.css';
export default function App() {
  const { snapshot, connected } = useLiveStream();
  const [selectedId, setSelectedId] = useState(null);
  const [selectedTask, setSelectedTask] = useState(null);
  const [busyReplay, setBusyReplay] = useState(false);

  // Flat index of every task currently visible in the snapshot.
  const taskIndex = useMemo(() => {
    const idx = {};
    const cols = snapshot?.columns || {};
    for (const list of Object.values(cols)) {
      for (const t of list) idx[t.id] = t;
    }
    return idx;
  }, [snapshot]);

  // Keep the open drawer in sync with live snapshots; fall back to a fetch if
  // the task scrolled out of the broadcast window.
  useEffect(() => {
    if (!selectedId) return;
    if (taskIndex[selectedId]) {
      setSelectedTask(taskIndex[selectedId]);
    } else {
      let active = true;
      api
        .task(selectedId)
        .then((t) => active && setSelectedTask(t))
        .catch(() => {});
      return () => {
        active = false;
      };
    }
  }, [selectedId, taskIndex]);

  const openTask = useCallback((task) => {
    setSelectedId(task.id);
    setSelectedTask(task);
  }, []);

  const closeTask = useCallback(() => {
    setSelectedId(null);
    setSelectedTask(null);
  }, []);

  const replayDlq = useCallback(async () => {
    setBusyReplay(true);
    try {
      await api.replayDlq();
    } finally {
      setBusyReplay(false);
    }
  }, []);

  return (
    <div className="grid-backdrop flex h-screen flex-col overflow-hidden">
      <TopBar snapshot={snapshot} connected={connected} />

      <div className="flex min-h-0 flex-1 flex-col xl:flex-row">
        <Sidebar snapshot={snapshot} />

        <main className="flex min-h-0 flex-1 flex-col p-3">
          <Pipeline
            snapshot={snapshot}
            onCardClick={openTask}
            onReplayDlq={replayDlq}
            busyReplay={busyReplay}
          />
        </main>
      </div>

      <TaskDrawer task={selectedTask} onClose={closeTask} />
    </div>
  );
}
