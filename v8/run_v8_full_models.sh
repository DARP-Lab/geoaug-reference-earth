#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 scripts/run_v8_npy.py --scenario all --profile full --stage all
python3 scripts/validate_v8_npy.py outputs/full_resolution_models/buzios/Buzios_3x3km_v8 --output outputs/full_resolution_models/buzios/validation_v8_full.json
python3 scripts/validate_v8_npy.py outputs/full_resolution_models/seal/SEAL_5x5km_v8 --output outputs/full_resolution_models/seal/validation_v8_full.json
