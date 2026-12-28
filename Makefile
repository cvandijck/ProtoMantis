PYTHON_VERSION = 3.12
VENV_NAME = .venv
DOCKER_TAG = protomantis

BUILD_DIR = ./_build
BUILD_WHEEL_DIR = $(BUILD_DIR)/wheel

UV = uv

.DEFAULT_GOAL := help

.PHONY: help install create-env install-project update-project install-pre-commit test test-quiet test-all pre-commit version build-wheels install-wheels build-docker test-docker run-app run-docker publish-wheels

help:
	@echo Available targets:
	@echo   install            - Create the environment, install the project, and install pre-commit hooks
	@echo   create-env         - Create the local virtual environment with Python $(PYTHON_VERSION)
	@echo   install-project    - Sync the project and its dependencies with uv.lock
	@echo   update-project     - Upgrade the dependencies in uv.lock and sync
	@echo   install-pre-commit - Install the pre-commit hooks
	@echo   test               - Run the test suite without slow tests, pass PYTEST_ARGS for more
	@echo   test-quiet         - Run the same tests, printing only failures and the summary
	@echo   test-all           - Run the test suite, slow tests included
	@echo   pre-commit         - Run the pre-commit checks on all files
	@echo   version            - Print the version setuptools-scm reads from the git tags
	@echo   build-wheels       - Build the wheel into $(BUILD_WHEEL_DIR)
	@echo   install-wheels     - Install the built wheel
	@echo   build-docker       - Build the Docker image as $(DOCKER_TAG)
	@echo   test-docker        - Open the app from the Docker image in a browser
	@echo   run-app            - Run the console entry point, pass ARGS
	@echo   run-docker         - Run the Docker image on http://localhost:8080, pass ARGS for docker run
	@echo   publish-wheels     - Publish the built wheel

install: create-env install-project install-pre-commit

create-env:
	$(info MAKE: Initializing environment in $(VENV_NAME) ...)
	$(UV) venv --python $(PYTHON_VERSION) $(VENV_NAME) --seed --clear

install-project:
	$(info MAKE: Installing project ...)
	$(UV) sync --refresh

update-project:
	$(info MAKE: Updating dependencies ...)
	$(UV) sync --upgrade --refresh

install-pre-commit:
	$(info MAKE: Installing pre-commit hooks ...)
	$(UV) run pre-commit install

test:
	$(info MAKE: Running tests ...)
	$(UV) run pytest tests $(PYTEST_ARGS)

# Leaves out the line per passing test; -qqq alone does not, as live logging prints one too.
test-quiet:
	$(info MAKE: Running tests quietly ...)
	$(UV) run pytest tests -qqq -o log_cli=false $(PYTEST_ARGS)

test-all:
	$(info MAKE: Running all tests ...)
	$(UV) run pytest tests -m "" $(PYTEST_ARGS)

pre-commit:
	$(info MAKE: Pre-commit hooks check over all files ...)
	$(UV) run pre-commit run --all-files

version:
	@$(UV) run python -m setuptools_scm

build-wheels:
	$(UV) build . --out-dir $(BUILD_WHEEL_DIR)

install-wheels:
	$(UV) pip install $(BUILD_WHEEL_DIR)/*.whl

# The build context has no .git, so the version goes in as a build argument.
build-docker:
	docker build --build-arg VERSION=$(shell $(UV) run python -m setuptools_scm) -t $(DOCKER_TAG) .

test-docker:
	PROTOMANTIS_TEST_IMAGE=$(DOCKER_TAG) $(UV) run pytest tests/docker_tests $(PYTEST_ARGS)

run-app:
	$(UV) run python -m protomantis $(ARGS)

run-docker:
	docker run -it --rm -p 127.0.0.1:8080:8080 $(ARGS) $(DOCKER_TAG)

publish-wheels:
	$(UV) publish $(BUILD_WHEEL_DIR)/*
