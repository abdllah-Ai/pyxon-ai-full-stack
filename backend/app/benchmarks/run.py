from __future__ import annotations

import json
import uuid
from datetime import datetime

from app.benchmarks.suite import run_benchmark
from app.db.session import SessionLocal
from app.db import models


def main(top_k: int = 5) -> int:
    metrics, details = run_benchmark(top_k=top_k)

    run_id = f"run_{uuid.uuid4().hex[:10]}"
    db = SessionLocal()
    try:
        db.add(models.BenchmarkRun(id=run_id, metrics=metrics, details=details))
        db.commit()
    finally:
        db.close()

    print(json.dumps({"run_id": run_id, "created_at": datetime.utcnow().isoformat(), "metrics": metrics}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
