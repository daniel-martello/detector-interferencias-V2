from pathlib import Path

from back.src.enacom.prediction_pipeline.pipeline.pipeline import Pipeline
from back.src.enacom.prediction_pipeline.rule.rules import BellShapeRule, SpuriousRule, PreTraiendModelRule, \
    NoiseThresholdRule

API_DIR = Path(__file__).resolve().parent
STATIC_LIVE_DIR = API_DIR / "static" / "live"
STATIC_LIVE_DIR.mkdir(parents=True, exist_ok=True)

IF_MODEL_PATH = API_DIR / "fm_2.joblib"
SMA_MODEL_PATH = API_DIR / "sma_2.joblib"
FM_RANGE_PATH = API_DIR / "fm_score_range.pkl"
SMA_RANGE_PATH = API_DIR / "sma_score_range.pkl"

def get_fm_pipeline():
    rules = [
        NoiseThresholdRule(),
        BellShapeRule(1,822,494,1150),
        SpuriousRule([820,824],[490,500]),
        SpuriousRule([820,824],[1148,1152]),
        PreTraiendModelRule(model_path=IF_MODEL_PATH, range_path=FM_RANGE_PATH)
    ]
    return Pipeline(rules)

def get_sma_pipeline():
    rules = [
        NoiseThresholdRule(),
        SpuriousRule([1050,1052],[0,527]),
        SpuriousRule([1050,1052],[1576,2100]),
        PreTraiendModelRule(model_path=SMA_MODEL_PATH, range_path=SMA_RANGE_PATH)
    ]
    return Pipeline(rules)