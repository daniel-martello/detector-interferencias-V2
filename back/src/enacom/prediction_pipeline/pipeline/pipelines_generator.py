from pathlib import Path
from back.src.enacom.prediction_pipeline.pipeline.pipeline import Pipeline
from back.src.enacom.prediction_pipeline.rule.rules import BellShapeRule, SpuriousRule, PreTraiendModelRule, \
    NoiseThresholdRule, PeakRule, XGboostRule, IFRule, SymmetryRule, GaussianShapeRule

API_DIR = Path(__file__).resolve().parent
STATIC_LIVE_DIR = API_DIR / "static" / "live"
STATIC_LIVE_DIR.mkdir(parents=True, exist_ok=True)

IF_MODEL_PATH = API_DIR / "fm_2.joblib"
SMA_MODEL_PATH = API_DIR / "sma_2.joblib"
FM_RANGE_PATH = API_DIR / "fm_score_range.pkl"
SMA_RANGE_PATH = API_DIR / "sma_score_range.pkl"
FM_250_MODEL_PATH = API_DIR / "FM_250 (1).joblib"
FM_250_RANGE_PATH = API_DIR / "FM_250_range (1).joblib"
FM_250_XGBOOST_MODEL_PATH = API_DIR / "xgboost_model.joblib"
FM_250_XGBOOST_RANGE_PATH = API_DIR / "xgboost_range.joblib"

def get_fm_pipeline():
    bell = BellShapeRule(1, 822, 494, 1150,"bell shape rule"),
    s1 = SpuriousRule([820, 824], [490, 500],"spurious rule 1"),
    s2 = SpuriousRule([820, 824], [1148, 1152],"spurious rule 2"),
    rules = [
        NoiseThresholdRule(),
        PreTraiendModelRule(model_path=IF_MODEL_PATH, range_path=FM_RANGE_PATH,name="isolation forest rule")
    ]
    return Pipeline(rules)

def get_sma_pipeline():
    s1 = SpuriousRule([1050, 1052], [0, 527],"spurious rule 1"),
    s2 = SpuriousRule([1050, 1052], [1576, 2100],"spurious rule 2"),
    rules = [
        NoiseThresholdRule(),
        PreTraiendModelRule(model_path=SMA_MODEL_PATH, range_path=SMA_RANGE_PATH,name="sma isolation forest rule")
    ]
    return Pipeline(rules)

def get_fm_250_pipeline():
    rules = [
        NoiseThresholdRule(),
        PeakRule("peak rule"),
        SymmetryRule("symmetry rule"),
        GaussianShapeRule(),
        PreTraiendModelRule(model_path=IF_MODEL_PATH, range_path=FM_RANGE_PATH, name="isolation forest rule"),
       # XGboostRule(model_path=FM_250_XGBOOST_MODEL_PATH, range_path=FM_250_XGBOOST_RANGE_PATH, name="XGBOOST"),
       # IFRule(model_path=FM_250_MODEL_PATH, range_path=FM_250_RANGE_PATH, name="Isolation Forest")
    ]
    return Pipeline(rules)