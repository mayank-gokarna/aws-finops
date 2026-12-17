.PHONY: install lint fmt test report mcp docker tf-validate

install:
	pip install -e ".[dev]"

lint:
	ruff check .
	ruff format --check .

fmt:
	ruff check --fix .
	ruff format .

test:
	pytest --cov=finops_agent --cov-report=term-missing

report:
	finops report -o reports/finops-report.md

mcp:
	finops mcp

docker:
	docker build -t aws-finops-agent .
	docker run --rm aws-finops-agent report

tf-validate:
	cd infra/terraform && terraform fmt -check && terraform init -backend=false && terraform validate
