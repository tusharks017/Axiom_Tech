#!/bin/sh
set -eu

if [ ! -f /app/ml/models/lead_scoring_model.joblib ] || [ ! -f /app/ml/models/conversion_model.joblib ]; then
  echo "ML artifacts are missing; generating synthetic training data and models..."
  python -m ml.pipelines.synthetic_data_generator --seed 42 --num-leads 5000 --output-dir /app/ml/data
  python -m ml.train_scoring --data-dir /app/ml/data --model-dir /app/ml/models
  python -m ml.train_conversion --data-dir /app/ml/data --model-dir /app/ml/models
fi

exec "$@"
