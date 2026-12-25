# make setup, then make all
.PHONY: setup all test serve
setup:
	pip install -r requirements.txt
all:
	python3 src/download.py
	python3 src/build.py
	python3 src/forecast.py
	python3 src/simulate.py
	python3 src/baselines.py
	python3 src/accuracy.py
	python3 src/decide.py
	python3 src/products.py
	python3 src/publish.py
	python3 -m pytest -q
test:
	python3 -m pytest -q
serve:
	python3 -m http.server 8000 --directory site
