from pathlib import Path
from back.src.enacom.prediction_pipeline.pipeline.pipeline import Pipeline
from back.src.enacom.prediction_pipeline.rule.rules import PreTraiendModelRule, \
    NoiseThresholdRule, PeakRule, GaussianShapeRule, HighestPointInMiddleRule, RippleRule, MultiModalRule, AsymmetryRule, BayesianGMMRule
from back.src.enacom.prediction_pipeline.rule.modulated_sound_rules import StereoModulatedSilenceRule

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
BAYESIAN_GMM_MODEL_PATH = API_DIR / "unsupervised_models" / "density_bayesian_gmm.pkl"

def get_fm_pipeline():
    rules = [
        NoiseThresholdRule(),
        PreTraiendModelRule(model_path=IF_MODEL_PATH, range_path=FM_RANGE_PATH,name="isolation forest rule")
    ]
    return Pipeline(rules)

def get_sma_pipeline():
    rules = [
        NoiseThresholdRule(),
        PreTraiendModelRule(model_path=SMA_MODEL_PATH, range_path=SMA_RANGE_PATH,name="sma isolation forest rule")
    ]
    return Pipeline(rules)

def get_fm_250_pipeline():
    rules = [
        StereoModulatedSilenceRule(),
        NoiseThresholdRule(),
        PeakRule("peak rule"),
        #SymmetryRule(),
        GaussianShapeRule(),
        RippleRule(),
        AsymmetryRule(),
        MultiModalRule(),
       # OscillatoryInterferenceRule(),
        HighestPointInMiddleRule(),
        BayesianGMMRule(model_path=BAYESIAN_GMM_MODEL_PATH, name="Bayesian GMM Rule"),
       # PreTraiendModelRule(model_path=IF_MODEL_PATH, range_path=FM_RANGE_PATH, name="isolation forest rule"),
       # XGboostRule(model_path=FM_250_XGBOOST_MODEL_PATH, range_path=FM_250_XGBOOST_RANGE_PATH, name="XGBOOST"),
       # IFRule(model_path=FM_250_MODEL_PATH, range_path=FM_250_RANGE_PATH, name="Isolation Forest")
    ]
    return Pipeline(rules)