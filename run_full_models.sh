#!/usr/bin/env bash
set -euo pipefail
export PYTHONPATH="$(cd "$(dirname "$0")" && pwd)/src"
python scripts/generate_models.py --scenario buzios --profile full --stage all --output outputs/full_resolution_models --z-chunk 24 --xy-block 16
python scripts/validate_models.py outputs/full_resolution_models/buzios/Buzios_3x3km --output outputs/full_resolution_models/buzios/validation.json
python scripts/generate_models.py --scenario seal --profile full --stage all --output outputs/full_resolution_models --z-chunk 24 --xy-block 16
python scripts/validate_models.py outputs/full_resolution_models/seal/SEAL_5x5km --output outputs/full_resolution_models/seal/validation.json
