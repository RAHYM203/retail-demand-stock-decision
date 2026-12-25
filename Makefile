# make setup, then make all
.PHONY: setup all test serve
setup:
	pip install -r requirements.txt
all:
	python3 src/run_all.py
test:
	python3 -m pytest -q
serve:
	python3 -m http.server 8000 --directory site
