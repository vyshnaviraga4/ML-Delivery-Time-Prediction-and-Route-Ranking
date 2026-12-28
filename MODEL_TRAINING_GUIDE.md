# Training Random Forest and XGBoost

`train_models.py` trains four models on the prepared, stratified 80/20 split:

| Task | Target column | Algorithm | Model file |
|---|---|---|---|
| Delivery time regression | `actual_delivery_min` | Random Forest | `models/random_forest_regressor.joblib` |
| Delivery time regression | `actual_delivery_min` | XGBoost | `models/xgboost_regressor.ubj` |
| On-time classification | `delivered_on_time` | Random Forest | `models/random_forest_classifier.joblib` |
| On-time classification | `delivered_on_time` | XGBoost | `models/xgboost_classifier.ubj` |

## Inputs

- `train.csv`: 745,688 rows, 45 columns (43 selected features + 2 targets)
- `test.csv`: 185,663 rows, 45 columns (same schema)
- Leaky ETA columns (`predicted_eta`, `updated_eta_if_traffic_increases`) are already excluded.
- Default `strict` feature set drops 3 likely post-delivery operational columns from training:
  `fuel_consumed_litres`, `fuel_cost_inr`, `courier_on_time_pct`. This leaves **40 features**.
  Use `--feature-set prepared` to include all 43 selected features for comparison.

## How to train

```powershell
# Full training (default: 60 RF trees, 200 XGBoost rounds)
python train_models.py

# Fast sanity check on 100k train / 30k test rows
python train_models.py --quick

# Include all 43 prepared features
python train_models.py --feature-set prepared

# Tune capacity / random seed
python train_models.py --trees 100 --rounds 400 --seed 42
```

Requires `pandas`, `numpy`, `scikit-learn`, `xgboost`, `joblib`.

## Key design choices

1. **Regression target is log-transformed** (`log1p(actual_delivery_min)`) before fitting;
   predictions are inverted with `expm1` and metrics reported in **minutes** on the original scale.
2. **Classification imbalance** (~15.9% positive) is handled with
   `class_weight="balanced_subsample"` for Random Forest and
   `scale_pos_weight = negatives / positives ≈ 5.29` for XGBoost.
3. Both models use histogram/tree-friendly settings and `n_jobs=-1` for 8 CPU cores.
4. Metrics are saved to `models/model_results.json` and `models/model_comparison.csv`.

## Full-data results (strict feature set, 185,663 test rows)

| Model | MAE (min) | RMSE (min) | Median AE (min) | R² | ROC-AUC | PR-AUC | F1 | Recall | Precision |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Random Forest | 202.09 | 1125.72 | 61.86 | 0.0548 | 0.8123 | 0.4727 | 0.4584 | 0.7593 | 0.3284 |
| XGBoost | 208.71 | 1138.10 | 64.92 | 0.0339 | 0.8025 | 0.4585 | 0.4477 | 0.7586 | 0.3176 |

## Important data caveat (read before interpreting regression scores)

- `delivered_on_time` is **exactly** `actual_delivery_min <= 60` on this dataset.
  Classification is therefore a thresholded version of the regression target.
- `actual_delivery_min` has an extreme heavy tail: median 151 min, 99th percentile 3,329 min,
  maximum 128,630 min (~89 days), while `recommended_route_min` is capped at 28.8 min.
  These extreme values dominate MAE/RMSE and suppress R² even though median error is ~62 min.
- No target values were altered, capped, or invented for this training run. If you want a
  regression model optimized for typical deliveries, treat the target tail explicitly
  (e.g., robust/Huber loss or a documented percentile cap) and report metrics on both
  the original and cleaned target scales.
