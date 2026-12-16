# Overnight camera run on the HP Omen: the whole pipeline (checks, data, R1 YOLO11n, R2 YOLO26n,
# evaluation, thresholds, model choice, ONNX, report). Run from the repository root:
#     powershell -ExecutionPolicy Bypass -File ml\overnight.ps1
# Extra arguments pass through, for example: -File ml\overnight.ps1 --batch 8
& .venv\Scripts\python.exe ml\pipeline.py @args
