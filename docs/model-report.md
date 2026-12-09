# Winter crash severity evaluation

**Task:** severe outcome among reported winter crashes
**Test year:** 2024
**Training/test rows:** 56065 / 10886

## Test-set class counts

`{'0': 10443, '1': 443}` (0 = other; 1 = severe)

## Metrics

| Model | Balanced accuracy | Severe precision | Severe recall | Severe F1 |
|---|---:|---:|---:|---:|
| majority_baseline | 0.500 | 0.000 | 0.000 | 0.000 |
| logistic_regression | 0.599 | 0.060 | 0.598 | 0.108 |
| decision_tree | 0.596 | 0.061 | 0.551 | 0.110 |

See `confusion_matrices.png` for error counts. A temporal holdout reduces optimistic leakage across years, but it does not establish causality or crash-occurrence risk.
