@echo off
cd /d "%~dp0"
python scripts\run_v8_npy.py --scenario all --profile full --stage all || exit /b 1
python scripts\validate_v8_npy.py outputs\full_resolution_models\buzios\Buzios_3x3km_v8 --output outputs\full_resolution_models\buzios\validation_v8_full.json || exit /b 1
python scripts\validate_v8_npy.py outputs\full_resolution_models\seal\SEAL_5x5km_v8 --output outputs\full_resolution_models\seal\validation_v8_full.json || exit /b 1
