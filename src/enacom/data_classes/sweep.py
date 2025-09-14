from pydantic import BaseModel
from datetime import datetime


class Sweep(BaseModel):
    mode: str
    freqs: list[int]
    powers: list[float]
    timestamp: datetime

def get_sweep_from_json(json) -> Sweep:
    return Sweep(
            mode=json["mode"],
            freqs=json["freqs"],
            powers=json["powers"],
            timestamp=datetime.fromisoformat(json["timestamp"])
    )