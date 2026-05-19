.PHONY: install dev test

install:
	python3 -m pip install -r requirements.txt

dev:
	uvicorn app.main:app --reload --port 8000

test:
	pytest
