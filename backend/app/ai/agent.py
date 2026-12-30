import json
import re
from datetime import timedelta

from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy import select, func

from app.ai import prompts
from app.ai.masking import Masker
from app.ai.providers import AIUnavailable
from app.db.tables import ai_calls, instructions, now

class FixDrafts(BaseModel):
    model_config = ConfigDict(extra="forbid")
    cause: str = Field(max_length=1000)
    sql: str = Field(max_length=1, max_length=10_000)

class Review(BaseModel):
    model_config = ConfigDict(extra="forbid")
    approve: bool
    concerns: list[str] = Field(default_factory=list, max_length=10)

class Agent:
    def __init__(self, provider, db, settings, incident_id: int):
        self.provider, self.db, self.settings, self.incident_id = provider, db, settings, incident_id 
        self.calls = 0
        self.hidden: set[str] = set()   # text values from the data; no models may see them

    def _ask(self, purpose:str, system: str, user:str, model: type[BaseModel]):
        used = self.db.one(select(func.count().label("n")).where(ai_calls.c.created_at > now() - timedelta(days=1)))
        if used["n"] >= self.settings.ai_daily_call_limit:
            raise AIUnavailable("daily AI call limit reached")
        masker = Masker()
        if self.hidden:
            words = "|".join(map(re.escape, sorted(self.hidden, key=len, reverse=True)))
            user = re.sub(rf"(?<![\w<])(?:{words})(?![\w>])", lambda m: masker._token("DATA", m.group(0)), user, flags=re.I)
        user = masker.mask(user)    # local models are masked too
        self.db.insert(ai_calls, provider=self.provider.name, purpose=purpose, incident_id=self.incident_id)
        self.calls += 1
        answer = self.provider.complete(system, user)
        if used_by := getattr(self.provider, "last", None):
            self.db.log("system","ai_model_used", self.incident_id, provider= used_by, purpose = purpose)
        answer = re.sub(r"^\s*```(?:json)?|```\s*$", "", answer.strip())
        data = json.loads(answer)
        if isinstance(data, dict):
            data = {k: masker.unmask(v) if isinstance(v, str) else
                        [masker.unmask(str(x)) for x in v] if isinstance(v, list) else v for k, v in data.items()}
        return model.model_validate(data)

    def draft(self, pipeline, spec, sql, error, inputs, feedback="") -> FixDraft | None:
        schema = {t: {c: str(f[c].dtype) for c in f.columns} for t, f in inputs.items()}
        names = {n.lower() for t, f in inputs.items() for n in (t, *f.columns)}
        self.hidden = {v for f in inputs.values() for c in f.select_dtypes(exclude=["number", "bool"]).columns
                       for v in f[c].dropna().astype(str).unique() if len(v) >= 3 and v.lower() not in names}
        notes = [r["text"] for r in self.db.all(select(instructions).where(instructions.c.active.is_(True)))]
        request = prompts.fix_request(pipeline, spec, sql, error, schema, notes, feedback)
        try:
            return self._ask("fix", prompts.FIXER, request, FixDraft)
        except (json.JSONDecodeError, ValidationError):
            return None  # answers in the wrong format are discarded

    def review(self, original_sql: str, new_sql: str, error: str) -> dict:
        user = (f"Original:\n<data>\n{original_sql}\n</data>\nError:\n<data>\n{error[:1000]}\n</data>\n"
                f"Proposed:\n<data>\n{new_sql}\n</data>")
        try:
            return self._ask("review", prompts.REVIEWER, user, Review).model_dump()
        except (json.JSONDecodeError, ValidationError, AIUnavailable) as problem:
            return {"approve": False, "concerns": [f"review unavailable: {type(problem).__name__}"]}
       
