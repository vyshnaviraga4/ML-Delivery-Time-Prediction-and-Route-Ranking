"""Train an XGBoost Regressor for delivery-time prediction on your real dataset.

Run anytime with:
    python train_model.py

Optional tuning example:
    python train_model.py --rounds 600 --depth 8 --learning-rate 0.05

Inputs (read-only, never modified):
    train.csv, test.csv in the same folder as this script

Outputs (all inside the models/ folder):
    xgb_preprocessing_pipeline.joblib  - fitted preprocessing pipeline only
    xgb_regressor.ubj                  - trained XGBoost Regressor only
    xgb_feature_columns.json           - exact input column order used
    xgb_evaluation_metrics.csv         - MAE, RMSE, R2 (and context metrics)
    xgb_feature_importance.csv         - gain / weight / cover per feature
    xgb_actual_vs_predicted.csv        - every test row: actual vs predicted
    xgb_actual_vs_predicted.png        - actual-vs-predicted graph
    xgb_training_summary.json          - settings and run details
"""

import argparse
import json
import os
import time

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from xgboost import XGBRegressor

import matplotlib
matplotlib.use("Agg")  # saves graphs to PNG without opening a window
import matplotlib.pyplot as plt

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TRAIN_PATH = os.path.join(BASE_DIR, "train.csv")
TEST_PATH = os.path.join(BASE_DIR, "test.csv")

# The actual delivery-time target column (continuous minutes).
TARGET_COL = "actual_delivery_min"

# Columns that must never be used as model inputs.
LEAKAGE_COLS = [
    "predicted_eta",                      # ETA prediction made before/for this order
    "updated_eta_if_traffic_increases",   # ETA updated using traffic outcome
    "delivered_on_time",                  # binary label computed from actual_delivery_min <= 60
]
POST_TRIP_COLS = [
    "fuel_consumed_litres",               # known only after the trip
    "fuel_cost_inr",                      # known only after the trip
    "courier_on_time_pct",                # operational outcome statistic
]
NON_PREDICTIVE_COLS = [
    "order_id", "delivery_partner_id", "pickup_location",
    "delivery_destination", "order_datetime", "number_of_routes",
]


def parse_args():
    p = argparse.ArgumentParser(description="Train XGBoost Regressor on real delivery data.")
    p.add_argument("--rounds", type=int, default=500, help="XGBoost n_estimators")
    p.add_argument("--depth", type=int, default=8, help="XGBoost max_depth")
    p.add_argument("--learning-rate", type=float, default=0.05)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--output-dir", default=os.path.join(BASE_DIR, "models"))
    p.add_argument("--log-target", action="store_true",
                   help="Train on log1p(actual_delivery_min) instead of raw minutes")
    return p.parse_args()


def build_preprocessor(X_train):
    """Build preprocessing for numeric and categorical columns separately.

    - Numeric columns: median imputation (only fills genuinely missing cells).
    - Categorical/text columns: most-frequent imputation + one-hot encoding.
    Currently train.csv has 0 missing values and 0 text columns, so the
    preprocessor passes the real values through unchanged. It is still included
    so re-running the script on data with missing/text columns works correctly.
    """
    numeric_cols = [c for c in X_train.columns
                    if not pd.api.types.is_object_dtype(X_train[c])
                    and not pd.api.types.is_string_dtype(X_train[c])
                    and not isinstance(X_train[c].dtype, pd.CategoricalDtype)
                    and not pd.api.types.is_bool_dtype(X_train[c])]
    categorical_cols = [c for c in X_train.columns if c not in numeric_cols]

    numeric_pipe = Pipeline([("imputer", SimpleImputer(strategy="median"))])
    categorical_pipe = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
    ])
    preprocessor = ColumnTransformer(
        transformers=[
            ("num", numeric_pipe, numeric_cols),
            ("cat", categorical_pipe, categorical_cols),
        ],
        remainder="drop",
        verbose_feature_names_out=True,
    )
    return preprocessor, numeric_cols, categorical_cols


def make_graph(actual, predicted, path, sample_size=20000, seed=42):
    """Create an actual-vs-predicted scatter plot plus an absolute-error histogram."""
    rng = np.random.default_rng(seed)
    n = len(actual)
    idx = rng.choice(n, size=min(sample_size, n), replace=False)
    a_s, p_s = actual[idx], predicted[idx]

    fig, axes = plt.subplots(1, 2, figsize=(14, 5.8))
    # Log scale keeps both short and very long deliveries readable.
    axes[0].scatter(a_s, p_s, s=8, alpha=0.25, color="#1f77b4")
    lo = min(a_s.min(), p_s.min())
    hi = max(a_s.max(), p_s.max())
    axes[0].plot([lo, hi], [lo, hi], "r--", linewidth=1.5, label="Perfect prediction (y = x)")
    axes[0].set_xscale("symlog", linthresh=1)
    axes[0].set_yscale("symlog", linthresh=1)
    axes[0].set_xlabel("Actual delivery time (minutes, symlog scale)")
    axes[0].set_ylabel("Predicted delivery time (minutes, symlog scale)")
    axes[0].set_title(f"Actual vs Predicted (sample of {len(idx):,} test rows)")
    axes[0].legend(loc="upper left")
    axes[0].grid(True, alpha=0.3)

    abs_err = np.abs(actual - predicted)
    bins = np.logspace(0, np.log10(max(abs_err.max(), 10)), 55)
    axes[1].hist(abs_err, bins=bins, color="#ff7f0e", alpha=0.85)
    axes[1].set_xscale("log")
    axes[1].set_yscale("log")
    axes[1].set_xlabel("Absolute error in minutes (log scale)")
    axes[1].set_ylabel("Number of test orders (log scale)")
    axes[1].set_title("Prediction Error Distribution (all test rows)")
    axes[1].grid(True, alpha=0.3)

    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def main():
    args = parse_args()
    os.makedirs(args.output_dir, exist_ok=True)
    t0 = time.time()

    print("STEP 1: Load existing train.csv and test.csv (read-only)")
    train_df = pd.read_csv(TRAIN_PATH)
    test_df = pd.read_csv(TEST_PATH)
    print(f"  train.csv: {train_df.shape[0]:,} rows x {train_df.shape[1]} columns")
    print(f"  test.csv : {test_df.shape[0]:,} rows x {test_df.shape[1]} columns")

    print("\nSTEP 2: Verify the delivery-time target column")
    if TARGET_COL not in train_df.columns or TARGET_COL not in test_df.columns:
        raise ValueError(f"Required target column '{TARGET_COL}' not found in both files.")
    print(f"  Target: '{TARGET_COL}' (delivery time in minutes)")
    print(f"  Train target: median={train_df[TARGET_COL].median():.1f}, "
          f"mean={train_df[TARGET_COL].mean():.1f}, max={train_df[TARGET_COL].max():.1f}")
    print(f"  Test target : median={test_df[TARGET_COL].median():.1f}, "
          f"mean={test_df[TARGET_COL].mean():.1f}, max={test_df[TARGET_COL].max():.1f}")

    print("\nSTEP 3: Select features and exclude leakage / non-predictive columns")
    excluded = [c for c in dict.fromkeys(
        [TARGET_COL] + LEAKAGE_COLS + POST_TRIP_COLS + NON_PREDICTIVE_COLS
    ) if c in train_df.columns]
    feature_cols = [c for c in train_df.columns if c not in excluded]
    if list(test_df.columns) != list(train_df.columns):
        raise ValueError("train.csv and test.csv columns do not match.")
    for c in LEAKAGE_COLS:
        if c in feature_cols:
            raise RuntimeError(f"Leakage column '{c}' is still in the feature list!")
    X_train = train_df[feature_cols].copy()
    X_test = test_df[feature_cols].copy()
    y_train = train_df[TARGET_COL].astype(np.float64).to_numpy()
    y_test = test_df[TARGET_COL].astype(np.float64).to_numpy()
    print(f"  Excluded ({len(excluded)}): {', '.join(excluded)}")
    print(f"  Selected features ({len(feature_cols)}): {', '.join(feature_cols)}")
    print(f"  Missing cells: train={int(X_train.isna().sum().sum())}, "
          f"test={int(X_test.isna().sum().sum())}")

    print("\nSTEP 4: Fit preprocessing pipeline on training data only")
    preprocessor, numeric_cols, categorical_cols = build_preprocessor(X_train)
    X_train_proc = preprocessor.fit_transform(X_train)
    X_test_proc = preprocessor.transform(X_test)
    transformed_names = list(preprocessor.get_feature_names_out())
    # Keep feature names on the DataFrames so XGBoost reports readable importance names.
    X_train_proc = pd.DataFrame(X_train_proc, columns=transformed_names)
    X_test_proc = pd.DataFrame(X_test_proc, columns=transformed_names)
    print(f"  Numeric inputs: {len(numeric_cols)} | Categorical inputs: {len(categorical_cols)}")
    print(f"  Columns after preprocessing: {X_train_proc.shape[1]}")

    pipeline_path = os.path.join(args.output_dir, "xgb_preprocessing_pipeline.joblib")
    joblib.dump(preprocessor, pipeline_path)
    with open(os.path.join(args.output_dir, "xgb_feature_columns.json"), "w", encoding="utf-8") as f:
        json.dump({"target_column": TARGET_COL, "input_feature_columns": feature_cols,
                   "excluded_columns": excluded,
                   "transformed_feature_names": transformed_names}, f, indent=2)
    print(f"  Saved preprocessing pipeline -> {pipeline_path}")

    print("\nSTEP 5: Train XGBoost Regressor on the real training split")
    fit_y = np.log1p(np.maximum(y_train, 0)) if args.log_target else y_train
    model = XGBRegressor(
        n_estimators=args.rounds,
        max_depth=args.depth,
        learning_rate=args.learning_rate,
        subsample=0.8,
        colsample_bytree=0.8,
        min_child_weight=10,
        objective="reg:squarederror",
        tree_method="hist",
        n_jobs=-1,
        random_state=args.seed,
    )
    model.fit(X_train_proc, fit_y)
    model_path = os.path.join(args.output_dir, "xgb_regressor.ubj")
    model.save_model(model_path)
    print(f"  Trained {args.rounds} trees (max_depth={args.depth}, lr={args.learning_rate}, "
          f"target={'log1p' if args.log_target else 'raw minutes'})")
    print(f"  Saved XGBoost model -> {model_path}")

    print("\nSTEP 6: Predict on the untouched test split and evaluate")
    raw_pred = model.predict(X_test_proc)
    predicted = np.expm1(raw_pred) if args.log_target else raw_pred
    predicted = np.maximum(predicted, 0.0)
    mae = float(mean_absolute_error(y_test, predicted))
    rmse = float(np.sqrt(mean_squared_error(y_test, predicted)))
    r2 = float(r2_score(y_test, predicted))
    medae = float(np.median(np.abs(y_test - predicted)))
    print(f"  MAE  = {mae:.2f} minutes")
    print(f"  RMSE = {rmse:.2f} minutes")
    print(f"  R2   = {r2:.4f}")
    print(f"  Median AE = {medae:.2f} minutes | "
          f"mean actual = {y_test.mean():.1f}, mean predicted = {predicted.mean():.1f}")

    metrics_df = pd.DataFrame([
        {"metric": "MAE", "value": mae, "unit": "minutes",
         "description": "Mean Absolute Error on test.csv"},
        {"metric": "RMSE", "value": rmse, "unit": "minutes",
         "description": "Root Mean Squared Error on test.csv"},
        {"metric": "R2", "value": r2, "unit": "score",
         "description": "R-squared on test.csv"},
        {"metric": "Median_AE", "value": medae, "unit": "minutes",
         "description": "Median absolute error (robust to extreme delays)"},
        {"metric": "Mean_Actual", "value": float(y_test.mean()), "unit": "minutes",
         "description": "Average actual delivery time in test.csv"},
        {"metric": "Mean_Predicted", "value": float(predicted.mean()), "unit": "minutes",
         "description": "Average predicted delivery time"},
        {"metric": "Test_Rows", "value": float(len(y_test)), "unit": "rows",
         "description": "Number of evaluated test orders"},
    ])
    metrics_path = os.path.join(args.output_dir, "xgb_evaluation_metrics.csv")
    metrics_df.to_csv(metrics_path, index=False)
    print(f"  Saved evaluation metrics -> {metrics_path}")

    print("\nSTEP 7: Save actual-vs-predicted comparison and graph")
    comparison_df = pd.DataFrame({
        "actual_delivery_min": y_test,
        "predicted_delivery_min": predicted,
        "error_min": y_test - predicted,
        "absolute_error_min": np.abs(y_test - predicted),
    })
    comparison_path = os.path.join(args.output_dir, "xgb_actual_vs_predicted.csv")
    comparison_df.to_csv(comparison_path, index=False)
    graph_path = os.path.join(args.output_dir, "xgb_actual_vs_predicted.png")
    make_graph(y_test, predicted, graph_path)
    print(f"  Saved comparison CSV ({len(comparison_df):,} rows) -> {comparison_path}")
    print(f"  Saved graph -> {graph_path}")

    print("\nSTEP 8: Generate feature importance report")
    booster = model.get_booster()
    score_types = ["gain", "weight", "cover"]
    scores = {s: booster.get_score(importance_type=s) for s in score_types}
    all_names = sorted(set().union(*[set(d.keys()) for d in scores.values()]))
    # Handle fallback names (f0, f1, ...) if feature_names were not attached.
    name_map = {f"f{i}": n for i, n in enumerate(transformed_names)}
    importance_rows = []
    for raw_name in all_names:
        name = name_map.get(raw_name, raw_name)
        importance_rows.append({
            "feature": name,
            "gain": float(scores["gain"].get(raw_name, 0.0)),
            "weight": float(scores["weight"].get(raw_name, 0.0)),
            "cover": float(scores["cover"].get(raw_name, 0.0)),
        })
    importance_df = pd.DataFrame(importance_rows).sort_values("gain", ascending=False)
    importance_path = os.path.join(args.output_dir, "xgb_feature_importance.csv")
    importance_df.to_csv(importance_path, index=False)
    print(f"  Saved feature importance ({len(importance_df)} features) -> {importance_path}")
    print("  Top 10 features by gain:")
    for _, r in importance_df.head(10).iterrows():
        print(f"    {r['feature']:<35} gain={r['gain']:,.1f}  splits={r['weight']:,.0f}")

    summary = {
        "train_file": TRAIN_PATH, "test_file": TEST_PATH,
        "target_column": TARGET_COL,
        "n_features": len(feature_cols), "feature_columns": feature_cols,
        "excluded_columns": excluded,
        "train_rows": int(len(train_df)), "test_rows": int(len(test_df)),
        "missing_values_train": int(X_train.isna().sum().sum()),
        "missing_values_test": int(X_test.isna().sum().sum()),
        "model_params": model.get_params(),
        "log_target": bool(args.log_target),
        "metrics": {"MAE": mae, "RMSE": rmse, "R2": r2, "Median_AE": medae},
        "artifacts": {
            "model": model_path, "preprocessing_pipeline": pipeline_path,
            "metrics_csv": metrics_path, "feature_importance_csv": importance_path,
            "actual_vs_predicted_csv": comparison_path, "actual_vs_predicted_graph": graph_path,
        },
        "runtime_seconds": round(time.time() - t0, 1),
    }
    with open(os.path.join(args.output_dir, "xgb_training_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, default=str)

    print(f"\nDONE in {time.time() - t0:.1f}s. All outputs are in {args.output_dir}")


if __name__ == "__main__":
    main()
