import json
import os
import time
from dataclasses import dataclass
from typing import Optional


@dataclass
class TraceEvent:
    run_id: str
    scenario_id: str
    node: str
    stage: str
    topic: str
    trace_id: str
    seq: int
    t0_mono_ns: int
    t_mono_ns: int


class TraceWriter:
    """
    Minimal JSONL writer. Safe for PoC usage; for heavy loads, switch to buffered/Parquet later.
    """
    def __init__(self, filepath: Optional[str], run_id: str, scenario_id: str):
        self.filepath = filepath
        self.run_id = run_id
        self.scenario_id = scenario_id
        self._fh = None
        if filepath:
            os.makedirs(os.path.dirname(filepath), exist_ok=True)
            self._fh = open(filepath, "a", encoding="utf-8")

    def emit(self, *, node: str, stage: str, topic: str, trace_id: str, seq: int, t0_mono_ns: int):
        if not self._fh:
            return
        evt = TraceEvent(
            run_id=self.run_id,
            scenario_id=self.scenario_id,
            node=node,
            stage=stage,
            topic=topic,
            trace_id=trace_id,
            seq=seq,
            t0_mono_ns=t0_mono_ns,
            t_mono_ns=time.monotonic_ns(),
        )
        self._fh.write(json.dumps(evt.__dict__) + "\n")
        self._fh.flush()

    def close(self):
        if self._fh:
            self._fh.close()
            self._fh = None
