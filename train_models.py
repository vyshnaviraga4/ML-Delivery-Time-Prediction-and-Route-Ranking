"""Train Random Forest and XGBoost models for delivery time prediction and on-time classification.

Usage:
    python train_models.py                         # full training, strict pre-dispatch features
    python train_models.py --quick                  # fast sanity check on 100k train / 30k test rows
    python train_models.py --feature-set prepared   # use all 43 selected features from train.csv

Targets:
    actual_delivery_min -> regression (log1p target, metrics reported in minutes)
    delivered_on_time   -> classification (imbalanced; class weighting applied)

Feature sets:
    strict   (default): excludes likely post-delivery/operational fields
                        fuel_consumed_litres, fuel_cost_inr, courier_on_time_pct
    prepared: uses all 43 features already present in train.csv/test.csv
"""

import argparse
import json
import os
import time

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    mean_squared_error,
    precision_score,
    r2_score,
    recall_score,
    roc_auc_score,
)
from xgboost import XGBClassifier, XGBRegressor

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TRAIN_PATH = os.path.join(BASE_DIR, "train.csv")
TEST_PATH = os.path.join(BASE_DIR, "test.csv")
TARGET_REG = "actual_delivery_min"
TARGET_CLF = "delivered_on_time"
POST_TRIP_COLS = ["fuel_consumed_litres", "fuel_cost_inr", "courier_on_time_pct"]


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("--feature-set", choices=["strict", "prepared"], default="strict")
    p.add_argument("--trees", type=int, default=60, help="Random Forest n_estimators")
    p.add_argument("--rounds", type=int, default=200, help="XGBoost n_estimators")
    p.add_argument("--max-train", type=int, default=None, help="Optional train row limit")
    p.add_argument("--max-test", type=int, default=None, help="Optional test row limit")
    p.add_argument("--quick", action="store_true", help="Short sanity run (100k/30k, 10 trees, 30 rounds)")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--output-dir", default=os.path.join(BASE_DIR, "models"))
    args = p.parse_args()
    if args.quick:
        args.max_train = args.max_train or 100000
        args.max_test = args.max_test or 30000
        args.trees = 10
        args.rounds = 30
    return args


def timed(label, fn):
    t0 = time.time()
    print(f"[START] {label}", flush=True)
    result = fn()
    print(f"[DONE ] {label} in {time.time() - t0:.1f}s", flush=True)
    return result


def main():
    args = parse_args()
    os.makedirs(args.output_dir, exist_ok=True)

    print(f"Loading {TRAIN_PATH} and {TEST_PATH} ...", flush=True)
    train = pd.read_csv(TRAIN_PATH)
    test = pd.read_csv(TEST_PATH)

    if args.max_train and args.max_train < len(train):
        train = train.sample(n=args.max_train, random_state=args.seed).reset_index(drop=True)
    if args.max_test and args.max_test < len(test):
        test = test.sample(n=args.max_test, random_state=args.seed).reset_index(drop=True)

    drop_cols = [TARGET_REG, TARGET_CLF]
    if args.feature_set == "strict":
        drop_cols += POST_TRIP_COLS

    feature_cols = [c for c in train.columns if c not in drop_cols]
    X_train = train[feature_cols].astype(np.float32)
    X_test = test[feature_cols].astype(np.float32)
    y_reg_train = train[TARGET_REG].astype(np.float64).values
    y_reg_test = test[TARGET_REG].astype(np.float64).values
    y_clf_train = train[TARGET_CLF].astype(int).values
    y_clf_test = test[TARGET_CLF].astype(int).values

    # Log transform for highly skewed regression target.
    y_log_train = np.log1p(np.maximum(y_reg_train, 0))
    y_log_test = np.log1p(np.maximum(y_reg_test, 0))
    scale_pos_weight = float((y_clf_train == 0).sum() / max((y_clf_train == 1).sum(), 1))

    print(
        f"Rows: train={len(X_train)}, test={len(X_test)} | "
        f"features={len(feature_cols)} | feature_set={args.feature_set} | "
        f"pos_rate_train={y_clf_train.mean():.4f}, test={y_clf_test.mean():.4f} | "
        f"scale_pos_weight={scale_pos_weight:.2f}",
        flush=True,
    )

    results = {
        "feature_set": args.feature_set,
        "dropped_columns": POST_TRIP_COLS if args.feature_set == "strict" else [],
        "n_features": len(feature_cols),
        "feature_columns": feature_cols,
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "target_positive_rate_train": float(y_clf_train.mean()),
        "target_positive_rate_test": float(y_clf_test.mean()),
        "models": {},
    }

    def eval_reg(name, pred_log):
        pred = np.maximum(np.expm1(pred_log), 0.0)
        truth = y_reg_test
        m = {
            "mae_min": float(mean_absolute_error(truth, pred)),
            "rmse_min": float(np.sqrt(mean_squared_error(truth, pred))),
            "median_ae_min": float(np.median(np.abs(truth - pred))),
            "r2_original_scale": float(r2_score(truth, pred)),
            "mae_log": float(mean_absolute_error(y_log_test, pred_log)),
            "rmse_log": float(np.sqrt(mean_squared_error(y_log_test, pred_log))),
        }
        print(f"  {name} regression: MAE={m['mae_min']:.2f} min, RMSE={m['rmse_min']:.2f} min, "
              f"MedAE={m['median_ae_min']:.2f} min, R2={m['r2_original_scale']:.4f}", flush=True)
        results["models"].setdefault(name, {})["regression"] = m

    def eval_clf(name, proba):
        pred = (proba >= 0.5).astype(int)
        tn, fp, fn, tp = confusion_matrix(y_clf_test, pred, labels=[0, 1]).ravel()
        m = {
            "accuracy": float(accuracy_score(y_clf_test, pred)),
            "precision": float(precision_score(y_clf_test, pred, zero_division=0)),
            "recall": float(recall_score(y_clf_test, pred, zero_division=0)),
            "f1": float(f1_score(y_clf_test, pred, zero_division=0)),
            "roc_auc": float(roc_auc_score(y_clf_test, proba)),
            "pr_auc": float(average_precision_score(y_clf_test, proba)),
            "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
        }
        print(f"  {name} classification: ROC-AUC={m['roc_auc']:.4f}, PR-AUC={m['pr_auc']:.4f}, "
              f"F1={m['f1']:.4f}, Recall={m['recall']:.4f}, Precision={m['precision']:.4f}", flush=True)
        results["models"].setdefault(name, {})["classification"] = m

    # ---- Random Forest: Regression ----
    rf_reg = timed(
        f"RandomForestRegressor(trees={args.trees})",
        lambda: RandomForestRegressor(
            n_estimators=args.trees,
            max_depth=14,
            min_samples_leaf=10,
            max_features=0.5,
            n_jobs=-1,
            random_state=args.seed,
        ).fit(X_train, y_log_train),
    )
    eval_reg("random_forest", rf_reg.predict(X_test))
    joblib.dump(rf_reg, os.path.join(args.output_dir, "random_forest_regressor.joblib"), compress=3)

    # ---- Random Forest: Classification ----
    rf_clf = timed(
        f"RandomForestClassifier(trees={args.trees})",
        lambda: RandomForestClassifier(
            n_estimators=args.trees,
            max_depth=14,
            min_samples_leaf=10,
            max_features="sqrt",
            class_weight="balanced_subsample",
            n_jobs=-1,
            random_state=args.seed,
        ).fit(X_train, y_clf_train),
    )
    eval_clf("random_forest", rf_clf.predict_proba(X_test)[:, 1])
    joblib.dump(rf_clf, os.path.join(args.output_dir, "random_forest_classifier.joblib"), compress=3)

    # ---- XGBoost: Regression ----
    xgb_reg = timed(
        f"XGBRegressor(rounds={args.rounds})",
        lambda: XGBRegressor(
            n_estimators=args.rounds,
            max_depth=6,
            learning_rate=0.05,
            subsample=0.8,
            colsample_bytree=0.8,
            min_child_weight=10,
            objective="reg:squarederror",
            tree_method="hist",
            n_jobs=-1,
            random_state=args.seed,
        ).fit(X_train, y_log_train),
    )
    eval_reg("xgboost", xgb_reg.predict(X_test))
    xgb_reg.save_model(os.path.join(args.output_dir, "xgboost_regressor.ubj"))

    # ---- XGBoost: Classification ----
    xgb_clf = timed(
        f"XGBClassifier(rounds={args.rounds})",
        lambda: XGBClassifier(
            n_estimators=args.rounds,
            max_depth=6,
            learning_rate=0.05,
            subsample=0.8,
            colsample_bytree=0.8,
            min_child_weight=10,
            scale_pos_weight=scale_pos_weight,
            eval_metric="logloss",
            tree_method="hist",
            n_jobs=-1,
            random_state=args.seed,
        ).fit(X_train, y_clf_train),
    )
    eval_clf("xgboost", xgb_clf.predict_proba(X_test)[:, 1])
    xgb_clf.save_model(os.path.join(args.output_dir, "xgboost_classifier.ubj"))

    results_path = os.path.join(args.output_dir, "model_results.json")
    with open(results_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    comparison_rows = []
    for model_name, tasks in results["models"].items():
        reg = tasks.get("regression", {})
        clf = tasks.get("classification", {})
        comparison_rows.append({
            "model": model_name,
            "mae_min": reg.get("mae_min"),
            "rmse_min": reg.get("rmse_min"),
            "r2_original_scale": reg.get("r2_original_scale"),
            "roc_auc": clf.get("roc_auc"),
            "pr_auc": clf.get("pr_auc"),
            "f1": clf.get("f1"),
            "recall": clf.get("recall"),
            "precision": clf.get("precision"),
        })
    pd.DataFrame(comparison_rows).to_csv(
        os.path.join(args.output_dir, "model_comparison.csv"), index=False
    )

    print(f"\nSaved results to {results_path}", flush=True)
    print(f"Saved models to {args.output_dir}", flush=True)


if __name__ == "__main__":
    main()
