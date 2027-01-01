# Natively Vision Benchmark. macOS (Apple silicon) lab; every target is resumable.
PY      := .venv/bin/python
MLXPY   := .data/venvs/mlx/bin/python
export PYTHONPATH := src
export PLAYWRIGHT_BROWSERS_PATH := $(CURDIR)/.data/playwright

.PHONY: doctor dataset sequences test smoke screen report router persistent parallel sanity downstream clean-reports

doctor:            ## sanitized hardware.json
	$(PY) -m natively_bench doctor
dataset:           ## render 500 fixtures + 240 variants (deterministic, seed 20261122)
	$(PY) -m natively_bench dataset
sequences:         ## persistent-screen frame sequences
	$(PY) -m natively_bench.dataset.sequences
test:              ## evaluator unit tests
	$(PY) -m pytest -q tests
smoke:             ## 3-image smoke of the always-available engines
	$(PY) -m natively_bench smoke applevision_accurate ppocrv6_tiny_onnx --set smoke3 --run-id smoke_check
screen:            ## smoke + screening for CONFIGS="a b c" (default: all OCR engines)
	$(PY) scripts/drive_queue.py --screen $(or $(CONFIGS),applevision_accurate ppocrv6_tiny_onnx ppocrv6_small_onnx)
report:            ## score everything and write reports/
	$(PY) -m natively_bench report
router:
	$(PY) -m natively_bench.pipelines.router applevision_accurate ppocrv6_small_onnx $(VLM)
persistent:
	$(PY) -m natively_bench.pipelines.persistent applevision_accurate ppocrv6_tiny_onnx
parallel:
	$(PY) -m natively_bench.pipelines.parallel applevision_accurate ppocrv6_tiny_onnx
sanity:
	$(PY) -m natively_bench.pipelines.sanity
downstream:        ## SOURCES="cfg__task ..." SET=screening
	$(PY) -m natively_bench.pipelines.downstream contexts $(or $(SET),screening) $(SOURCES)
	$(MLXPY) scripts/reasoner_mlx.py
	$(PY) -m natively_bench.pipelines.downstream score
