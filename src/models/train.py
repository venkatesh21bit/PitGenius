"""
Model training pipeline for pit strategy prediction.

Implements:
1. Rule-based baseline (heuristics)
2. XGBoost classifier for pit prediction (next 3 laps)
3. LightGBM classifier for pit prediction (alternative)
4. GBM regressor for lap time/tire wear prediction
"""
import pandas as pd
import numpy as np
from pathlib import Path
import joblib
from typing import Tuple, Dict, Any
from sklearn.model_selection import train_test_split, cross_val_score, StratifiedKFold
from sklearn.metrics import (
    classification_report, confusion_matrix, roc_auc_score, 
    precision_recall_curve, auc, mean_squared_error, mean_absolute_error, r2_score
)
from sklearn.preprocessing import LabelEncoder
import xgboost as xgb
import lightgbm as lgb


class RuleBasedPitPredictor:
    """
    Rule-based baseline for pit prediction using domain knowledge.
    
    Rules:
    1. Pit if tire_age > typical_stint_length
    2. Pit if fuel_critical
    3. Pit if degradation_rate > threshold and tire_age > min_laps
    4. Pit if many competitors have pitted and you haven't
    """
    
    def __init__(self, 
                 tire_age_threshold: float = 15,
                 degradation_threshold: float = 0.5,
                 min_tire_age_for_degradation: int = 8,
                 fuel_critical_threshold: float = 3.0,
                 competitor_pit_threshold: float = 0.5):
        self.tire_age_threshold = tire_age_threshold
        self.degradation_threshold = degradation_threshold
        self.min_tire_age_for_degradation = min_tire_age_for_degradation
        self.fuel_critical_threshold = fuel_critical_threshold
        self.competitor_pit_threshold = competitor_pit_threshold
    
    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """Predict pit likelihood using rules."""
        predictions = np.zeros(len(X), dtype=bool)
        
        # Rule 1: Old tires
        if 'tire_age_laps' in X.columns:
            tire_threshold = X.get('track_typical_stint', self.tire_age_threshold)
            predictions |= (X['tire_age_laps'] > tire_threshold * 0.9)
        
        # Rule 2: Fuel critical
        if 'estimated_fuel_laps' in X.columns:
            predictions |= (X['estimated_fuel_laps'] < self.fuel_critical_threshold)
        
        # Rule 3: High degradation + sufficient tire age
        if 'degradation_rate' in X.columns and 'tire_age_laps' in X.columns:
            predictions |= (
                (X['degradation_rate'] > self.degradation_threshold) & 
                (X['tire_age_laps'] > self.min_tire_age_for_degradation)
            )
        
        # Rule 4: Competitor strategy
        if 'pct_field_pitted' in X.columns and 'stint_number' in X.columns:
            predictions |= (
                (X['pct_field_pitted'] > self.competitor_pit_threshold) &
                (X['stint_number'] == 0)  # Haven't pitted yet
            )
        
        # Rule 5: Stint vs typical
        if 'stint_vs_typical' in X.columns:
            predictions |= (X['stint_vs_typical'] > 3)  # 3 laps over typical
        
        return predictions.astype(int)
    
    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        """Return probability-like scores (0 or 1 for rules)."""
        preds = self.predict(X)
        # Return as 2D array: [prob_no_pit, prob_pit]
        proba = np.zeros((len(preds), 2))
        proba[:, 1] = preds
        proba[:, 0] = 1 - preds
        return proba
    
    def save(self, path: Path):
        """Save rule parameters."""
        params = {
            'tire_age_threshold': self.tire_age_threshold,
            'degradation_threshold': self.degradation_threshold,
            'min_tire_age_for_degradation': self.min_tire_age_for_degradation,
            'fuel_critical_threshold': self.fuel_critical_threshold,
            'competitor_pit_threshold': self.competitor_pit_threshold
        }
        joblib.dump(params, path)
        print(f"  Saved rule-based model to: {path}")


def load_and_prepare_data(data_path: Path) -> Tuple[pd.DataFrame, list, list]:
    """
    Load features and prepare for modeling.
    
    Returns:
        df: Full dataframe
        numerical_features: List of numerical feature names
        categorical_features: List of categorical feature names
    """
    print("Loading features...")
    df = pd.read_parquet(data_path)
    
    # Load feature list
    feature_list_path = data_path.parent / "feature_list.txt"
    
    numerical_features = []
    categorical_features = []
    
    if feature_list_path.exists():
        with open(feature_list_path, 'r') as f:
            section = None
            for line in f:
                line = line.strip()
                if line.startswith('# Numerical'):
                    section = 'numerical'
                elif line.startswith('# Categorical'):
                    section = 'categorical'
                elif line and not line.startswith('#'):
                    if section == 'numerical':
                        numerical_features.append(line)
                    elif section == 'categorical':
                        categorical_features.append(line)
    
    print(f"  Loaded {len(df):,} rows")
    print(f"  {len(numerical_features)} numerical features")
    print(f"  {len(categorical_features)} categorical features")
    
    return df, numerical_features, categorical_features


def prepare_classification_data(
    df: pd.DataFrame,
    numerical_features: list,
    categorical_features: list,
    target_col: str = 'will_pit_within_3_laps',
    test_size: float = 0.2,
    random_state: int = 42
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
    """
    Prepare data for pit prediction classification.
    
    Returns:
        X_train, X_test, y_train, y_test
    """
    print(f"\nPreparing classification data for target: {target_col}")
    
    # Remove pit laps (can't predict during pit)
    df_clean = df[~df['pit_label']].copy()
    print(f"  Removed {(df['pit_label']).sum()} pit laps")
    print(f"  Training on {len(df_clean):,} laps")
    
    # Select features that exist
    available_numerical = [f for f in numerical_features if f in df_clean.columns]
    available_categorical = [f for f in categorical_features if f in df_clean.columns]
    
    all_features = available_numerical + available_categorical
    
    # Handle missing values
    X = df_clean[all_features].copy()
    
    # Fill numerical missing with median
    for col in available_numerical:
        if X[col].isna().any():
            X[col].fillna(X[col].median(), inplace=True)
    
    # Encode categorical features
    label_encoders = {}
    for col in available_categorical:
        le = LabelEncoder()
        X[col] = le.fit_transform(X[col].astype(str))
        label_encoders[col] = le
    
    y = df_clean[target_col].astype(int)
    
    # Train/test split
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=random_state, stratify=y
    )
    
    print(f"\n  Train set: {len(X_train):,} samples")
    print(f"    Positive: {y_train.sum()} ({y_train.sum()/len(y_train)*100:.2f}%)")
    print(f"  Test set: {len(X_test):,} samples")
    print(f"    Positive: {y_test.sum()} ({y_test.sum()/len(y_test)*100:.2f}%)")
    
    return X_train, X_test, y_train, y_test, label_encoders


def prepare_regression_data(
    df: pd.DataFrame,
    numerical_features: list,
    categorical_features: list,
    target_col: str = 'lap_time_delta',
    test_size: float = 0.2,
    random_state: int = 42
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
    """
    Prepare data for lap time/tire wear regression.
    
    Returns:
        X_train, X_test, y_train, y_test
    """
    print(f"\nPreparing regression data for target: {target_col}")
    
    # Remove pit laps and outliers
    df_clean = df[~df['pit_label']].copy()
    
    # Remove extreme outliers (lap_time_delta > 100 seconds is likely error)
    if target_col in df_clean.columns:
        df_clean = df_clean[df_clean[target_col] < 100].copy()
    
    print(f"  Training on {len(df_clean):,} laps")
    
    # Select features
    available_numerical = [f for f in numerical_features if f in df_clean.columns]
    available_categorical = [f for f in categorical_features if f in df_clean.columns]
    
    all_features = available_numerical + available_categorical
    
    # Handle missing values
    X = df_clean[all_features].copy()
    
    for col in available_numerical:
        if X[col].isna().any():
            X[col].fillna(X[col].median(), inplace=True)
    
    # Encode categorical
    label_encoders = {}
    for col in available_categorical:
        le = LabelEncoder()
        X[col] = le.fit_transform(X[col].astype(str))
        label_encoders[col] = le
    
    y = df_clean[target_col]
    
    # Train/test split
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=random_state
    )
    
    print(f"\n  Train set: {len(X_train):,} samples")
    print(f"    Mean target: {y_train.mean():.2f}")
    print(f"  Test set: {len(X_test):,} samples")
    print(f"    Mean target: {y_test.mean():.2f}")
    
    return X_train, X_test, y_train, y_test, label_encoders


def train_rule_based_baseline(X_train: pd.DataFrame, y_train: pd.Series) -> RuleBasedPitPredictor:
    """Train rule-based baseline."""
    print("\n" + "=" * 80)
    print("TRAINING RULE-BASED BASELINE")
    print("=" * 80)
    
    model = RuleBasedPitPredictor()
    
    # Evaluate on training data
    y_pred = model.predict(X_train)
    
    print("\nTraining performance:")
    print(classification_report(y_train, y_pred, target_names=['No Pit', 'Pit']))
    
    return model


def train_xgboost_classifier(
    X_train: pd.DataFrame, 
    y_train: pd.Series,
    X_test: pd.DataFrame,
    y_test: pd.Series
) -> xgb.XGBClassifier:
    """Train XGBoost classifier for pit prediction."""
    print("\n" + "=" * 80)
    print("TRAINING XGBOOST CLASSIFIER")
    print("=" * 80)
    
    # Calculate scale_pos_weight for imbalanced data
    neg_count = (y_train == 0).sum()
    pos_count = (y_train == 1).sum()
    scale_pos_weight = neg_count / pos_count
    
    print(f"\nClass imbalance ratio: {scale_pos_weight:.2f}")
    
    # XGBoost parameters
    params = {
        'max_depth': 6,
        'learning_rate': 0.05,
        'n_estimators': 200,
        'objective': 'binary:logistic',
        'eval_metric': 'auc',
        'scale_pos_weight': scale_pos_weight,
        'subsample': 0.8,
        'colsample_bytree': 0.8,
        'min_child_weight': 3,
        'random_state': 42,
        'n_jobs': -1
    }
    
    print("\nParameters:")
    for k, v in params.items():
        print(f"  {k}: {v}")
    
    # Train model
    model = xgb.XGBClassifier(**params)
    
    eval_set = [(X_train, y_train), (X_test, y_test)]
    
    model.fit(
        X_train, y_train,
        eval_set=eval_set,
        verbose=False
    )
    
    # Evaluate
    y_pred = model.predict(X_test)
    y_pred_proba = model.predict_proba(X_test)[:, 1]
    
    print("\n" + "-" * 80)
    print("TEST SET PERFORMANCE")
    print("-" * 80)
    print(classification_report(y_test, y_pred, target_names=['No Pit', 'Pit']))
    
    # ROC-AUC
    roc_auc = roc_auc_score(y_test, y_pred_proba)
    print(f"ROC-AUC Score: {roc_auc:.4f}")
    
    # Precision-Recall AUC
    precision, recall, _ = precision_recall_curve(y_test, y_pred_proba)
    pr_auc = auc(recall, precision)
    print(f"PR-AUC Score: {pr_auc:.4f}")
    
    # Confusion matrix
    cm = confusion_matrix(y_test, y_pred)
    print("\nConfusion Matrix:")
    print(f"  TN: {cm[0,0]:4d}  FP: {cm[0,1]:4d}")
    print(f"  FN: {cm[1,0]:4d}  TP: {cm[1,1]:4d}")
    
    return model


def train_lightgbm_classifier(
    X_train: pd.DataFrame,
    y_train: pd.Series,
    X_test: pd.DataFrame,
    y_test: pd.Series
) -> lgb.LGBMClassifier:
    """Train LightGBM classifier for pit prediction."""
    print("\n" + "=" * 80)
    print("TRAINING LIGHTGBM CLASSIFIER")
    print("=" * 80)
    
    # Calculate scale_pos_weight
    neg_count = (y_train == 0).sum()
    pos_count = (y_train == 1).sum()
    scale_pos_weight = neg_count / pos_count
    
    print(f"\nClass imbalance ratio: {scale_pos_weight:.2f}")
    
    # LightGBM parameters
    params = {
        'max_depth': 6,
        'learning_rate': 0.05,
        'n_estimators': 200,
        'objective': 'binary',
        'metric': 'auc',
        'scale_pos_weight': scale_pos_weight,
        'subsample': 0.8,
        'colsample_bytree': 0.8,
        'min_child_samples': 20,
        'random_state': 42,
        'n_jobs': -1,
        'verbose': -1
    }
    
    print("\nParameters:")
    for k, v in params.items():
        print(f"  {k}: {v}")
    
    # Train model
    model = lgb.LGBMClassifier(**params)
    
    eval_set = [(X_test, y_test)]
    
    model.fit(
        X_train, y_train,
        eval_set=eval_set,
        eval_metric='auc'
    )
    
    # Evaluate
    y_pred = model.predict(X_test)
    y_pred_proba = model.predict_proba(X_test)[:, 1]
    
    print("\n" + "-" * 80)
    print("TEST SET PERFORMANCE")
    print("-" * 80)
    print(classification_report(y_test, y_pred, target_names=['No Pit', 'Pit']))
    
    # ROC-AUC
    roc_auc = roc_auc_score(y_test, y_pred_proba)
    print(f"ROC-AUC Score: {roc_auc:.4f}")
    
    # Precision-Recall AUC
    precision, recall, _ = precision_recall_curve(y_test, y_pred_proba)
    pr_auc = auc(recall, precision)
    print(f"PR-AUC Score: {pr_auc:.4f}")
    
    # Confusion matrix
    cm = confusion_matrix(y_test, y_pred)
    print("\nConfusion Matrix:")
    print(f"  TN: {cm[0,0]:4d}  FP: {cm[0,1]:4d}")
    print(f"  FN: {cm[1,0]:4d}  TP: {cm[1,1]:4d}")
    
    return model


def train_gbm_regressor(
    X_train: pd.DataFrame,
    y_train: pd.Series,
    X_test: pd.DataFrame,
    y_test: pd.Series,
    model_type: str = 'lightgbm'
) -> Any:
    """Train GBM regressor for lap time/tire wear prediction."""
    print("\n" + "=" * 80)
    print(f"TRAINING {model_type.upper()} REGRESSOR")
    print("=" * 80)
    
    if model_type == 'lightgbm':
        params = {
            'max_depth': 8,
            'learning_rate': 0.05,
            'n_estimators': 300,
            'objective': 'regression',
            'metric': 'rmse',
            'subsample': 0.8,
            'colsample_bytree': 0.8,
            'min_child_samples': 20,
            'random_state': 42,
            'n_jobs': -1,
            'verbose': -1
        }
        
        model = lgb.LGBMRegressor(**params)
        
        eval_set = [(X_test, y_test)]
        model.fit(X_train, y_train, eval_set=eval_set, eval_metric='rmse')
        
    else:  # xgboost
        params = {
            'max_depth': 8,
            'learning_rate': 0.05,
            'n_estimators': 300,
            'objective': 'reg:squarederror',
            'eval_metric': 'rmse',
            'subsample': 0.8,
            'colsample_bytree': 0.8,
            'min_child_weight': 3,
            'random_state': 42,
            'n_jobs': -1
        }
        
        model = xgb.XGBRegressor(**params)
        
        eval_set = [(X_train, y_train), (X_test, y_test)]
        model.fit(X_train, y_train, eval_set=eval_set, verbose=False)
    
    print("\nParameters:")
    for k, v in params.items():
        print(f"  {k}: {v}")
    
    # Evaluate
    y_pred = model.predict(X_test)
    
    mse = mean_squared_error(y_test, y_pred)
    rmse = np.sqrt(mse)
    mae = mean_absolute_error(y_test, y_pred)
    r2 = r2_score(y_test, y_pred)
    
    print("\n" + "-" * 80)
    print("TEST SET PERFORMANCE")
    print("-" * 80)
    print(f"RMSE: {rmse:.4f}")
    print(f"MAE:  {mae:.4f}")
    print(f"R²:   {r2:.4f}")
    
    # Error distribution
    errors = y_test - y_pred
    print(f"\nError distribution:")
    print(f"  Mean error: {errors.mean():.4f}")
    print(f"  Std error:  {errors.std():.4f}")
    print(f"  Min error:  {errors.min():.4f}")
    print(f"  Max error:  {errors.max():.4f}")
    
    return model


def get_feature_importance(model: Any, feature_names: list, top_n: int = 15) -> pd.DataFrame:
    """Extract and display feature importance."""
    if hasattr(model, 'feature_importances_'):
        importances = model.feature_importances_
        
        importance_df = pd.DataFrame({
            'feature': feature_names,
            'importance': importances
        }).sort_values('importance', ascending=False)
        
        print(f"\nTop {top_n} Features:")
        print(importance_df.head(top_n).to_string(index=False))
        
        return importance_df
    else:
        print("\nModel does not have feature_importances_ attribute")
        return None


def save_models(models: Dict[str, Any], output_dir: Path):
    """Save all trained models."""
    output_dir.mkdir(parents=True, exist_ok=True)
    
    print("\n" + "=" * 80)
    print("SAVING MODELS")
    print("=" * 80)
    
    for name, model in models.items():
        if model is not None:
            model_path = output_dir / f"{name}.joblib"
            
            if isinstance(model, RuleBasedPitPredictor):
                model.save(model_path)
            else:
                joblib.dump(model, model_path)
                print(f"  Saved {name} to: {model_path}")
    
    print(f"\n[OK] All models saved to: {output_dir}")


def main():
    """Main training pipeline."""
    print("=" * 80)
    print("PIT STRATEGY MODEL TRAINING PIPELINE")
    print("=" * 80)
    
    # Paths
    data_dir = Path(r"c:\Users\91902\Documents\Other_Projects\Toyoto_hack_the_track\data\clean")
    model_dir = Path(r"c:\Users\91902\Documents\Other_Projects\Toyoto_hack_the_track\models")
    
    data_path = data_dir / "features_engineered.parquet"
    
    # Load data
    df, numerical_features, categorical_features = load_and_prepare_data(data_path)
    
    # -------------------------------------------------------------------------
    # PART 1: PIT PREDICTION CLASSIFICATION
    # -------------------------------------------------------------------------
    print("\n" + "=" * 80)
    print("PART 1: PIT PREDICTION (CLASSIFICATION)")
    print("=" * 80)
    
    X_train_clf, X_test_clf, y_train_clf, y_test_clf, encoders_clf = prepare_classification_data(
        df, numerical_features, categorical_features
    )
    
    # Train models
    rule_based = train_rule_based_baseline(X_train_clf, y_train_clf)
    
    # Evaluate rule-based on test set
    print("\n" + "-" * 80)
    print("RULE-BASED TEST SET PERFORMANCE")
    print("-" * 80)
    y_pred_rules = rule_based.predict(X_test_clf)
    print(classification_report(y_test_clf, y_pred_rules, target_names=['No Pit', 'Pit']))
    
    xgb_clf = train_xgboost_classifier(X_train_clf, y_train_clf, X_test_clf, y_test_clf)
    lgb_clf = train_lightgbm_classifier(X_train_clf, y_train_clf, X_test_clf, y_test_clf)
    
    # Feature importance for best classifier
    print("\n" + "=" * 80)
    print("FEATURE IMPORTANCE (LIGHTGBM CLASSIFIER)")
    print("=" * 80)
    importance_clf = get_feature_importance(lgb_clf, X_train_clf.columns.tolist(), top_n=15)
    
    # -------------------------------------------------------------------------
    # PART 2: LAP TIME / TIRE WEAR REGRESSION
    # -------------------------------------------------------------------------
    print("\n" + "=" * 80)
    print("PART 2: LAP TIME PREDICTION (REGRESSION)")
    print("=" * 80)
    
    X_train_reg, X_test_reg, y_train_reg, y_test_reg, encoders_reg = prepare_regression_data(
        df, numerical_features, categorical_features, target_col='lap_time_delta'
    )
    
    lgb_reg = train_gbm_regressor(
        X_train_reg, y_train_reg, X_test_reg, y_test_reg, model_type='lightgbm'
    )
    
    # Feature importance for regressor
    print("\n" + "=" * 80)
    print("FEATURE IMPORTANCE (LIGHTGBM REGRESSOR)")
    print("=" * 80)
    importance_reg = get_feature_importance(lgb_reg, X_train_reg.columns.tolist(), top_n=15)
    
    # -------------------------------------------------------------------------
    # SAVE MODELS
    # -------------------------------------------------------------------------
    models = {
        'rule_based_pit_predictor': rule_based,
        'xgboost_pit_classifier': xgb_clf,
        'lightgbm_pit_classifier': lgb_clf,
        'lightgbm_laptime_regressor': lgb_reg,
        'label_encoders_clf': encoders_clf,
        'label_encoders_reg': encoders_reg
    }
    
    save_models(models, model_dir)
    
    # Save feature importance
    if importance_clf is not None:
        importance_clf.to_csv(model_dir / 'feature_importance_classifier.csv', index=False)
        print(f"\n[OK] Saved classifier feature importance")
    
    if importance_reg is not None:
        importance_reg.to_csv(model_dir / 'feature_importance_regressor.csv', index=False)
        print(f"[OK] Saved regressor feature importance")
    
    # -------------------------------------------------------------------------
    # SUMMARY
    # -------------------------------------------------------------------------
    print("\n" + "=" * 80)
    print("TRAINING COMPLETE")
    print("=" * 80)
    print("\nModels saved:")
    print("  1. rule_based_pit_predictor.joblib")
    print("  2. xgboost_pit_classifier.joblib")
    print("  3. lightgbm_pit_classifier.joblib")
    print("  4. lightgbm_laptime_regressor.joblib")
    print("  5. label_encoders_clf.joblib")
    print("  6. label_encoders_reg.joblib")
    print("\nFeature importance:")
    print("  - feature_importance_classifier.csv")
    print("  - feature_importance_regressor.csv")
    print("\nNext steps:")
    print("  - Build API endpoints (src/api/main.py)")
    print("  - Create replay simulator (src/replay/replay.py)")
    print("  - Develop dashboard (frontend/)")


if __name__ == "__main__":
    main()
