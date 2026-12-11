import json
from pathlib import Path

from src.agent.schemas import ResearchBrief

Path("docs").mkdir(exist_ok=True)
schema = ResearchBrief.model_json_schema()
Path("docs/brief_schema.json").write_text(json.dumps(schema, indent=2), encoding="utf-8")
print("Wrote docs/brief_schema.json")
