"""Tests for GitHub Actions workflow YAML structure and validity."""

import yaml
import pytest

# PyYAML parses bare `on` as boolean True, so check for both
REQUIRED_TOP_LEVEL_KEYS_STR = {"name", "jobs"}
EXPECTED_WORKFLOW_FILES = {"main.yml", "main1.yml", "main2.yml", "main3.yml", "main4.yml", "tail.yml", "tests.yml"}


def _get_trigger(data):
    """Get the 'on' trigger config — PyYAML parses bare `on` as boolean True."""
    if "on" in data:
        return data["on"]
    if True in data:
        return data[True]
    return None


class TestWorkflowDiscovery:
    """Verify the expected set of workflow files exists."""

    def test_workflows_directory_exists(self, workflows_dir):
        assert workflows_dir.is_dir(), ".github/workflows directory must exist"

    def test_expected_workflow_files_present(self, workflows_dir):
        actual = {p.name for p in workflows_dir.glob("*.yml")}
        missing = EXPECTED_WORKFLOW_FILES - actual
        assert not missing, f"Missing workflow files: {missing}"

    def test_no_unexpected_workflow_files(self, workflows_dir):
        actual = {p.name for p in workflows_dir.glob("*.yml")}
        unexpected = actual - EXPECTED_WORKFLOW_FILES
        assert not unexpected, f"Unexpected workflow files: {unexpected}"


class TestWorkflowYAMLValidity:
    """Validate that every workflow file is parseable YAML."""

    def test_all_workflows_parse(self, all_workflow_paths):
        for path in all_workflow_paths:
            with open(path) as f:
                data = yaml.safe_load(f)
            assert data is not None, f"{path.name} parsed to None"
            assert isinstance(data, dict), f"{path.name} is not a YAML mapping"

    def test_all_workflows_have_required_keys(self, all_workflows):
        for path, data in all_workflows:
            missing = REQUIRED_TOP_LEVEL_KEYS_STR - set(
                k for k in data.keys() if isinstance(k, str)
            )
            assert not missing, f"{path.name} missing top-level keys: {missing}"
            trigger = _get_trigger(data)
            assert trigger is not None, (
                f"{path.name} missing 'on' trigger key"
            )


class TestWorkflowNames:
    """Verify every workflow has a non-empty name."""

    def test_name_is_non_empty_string(self, all_workflows):
        for path, data in all_workflows:
            name = data.get("name")
            assert isinstance(name, str) and len(name.strip()) > 0, (
                f"{path.name} must have a non-empty 'name' string"
            )


class TestWorkflowTriggers:
    """Validate trigger configuration."""

    def test_all_use_workflow_dispatch_or_ci_triggers(self, all_workflows):
        ci_triggers = {"push", "pull_request"}
        for path, data in all_workflows:
            trigger = _get_trigger(data)
            assert trigger is not None, f"{path.name} missing 'on' trigger"
            if isinstance(trigger, dict):
                has_dispatch = "workflow_dispatch" in trigger
                has_ci = bool(ci_triggers & set(trigger.keys()))
                assert has_dispatch or has_ci, (
                    f"{path.name} should use workflow_dispatch or CI triggers"
                )
            else:
                pytest.fail(f"{path.name} 'on' field is not a dict: {trigger}")


class TestWorkflowJobs:
    """Validate job definitions."""

    def test_jobs_is_non_empty_dict(self, all_workflows):
        for path, data in all_workflows:
            jobs = data.get("jobs")
            assert isinstance(jobs, dict) and len(jobs) > 0, (
                f"{path.name} must have at least one job"
            )

    def test_all_jobs_have_runs_on(self, all_workflows):
        for path, data in all_workflows:
            for job_name, job_def in data.get("jobs", {}).items():
                assert "runs-on" in job_def, (
                    f"{path.name} job '{job_name}' missing 'runs-on'"
                )

    def test_all_jobs_run_on_ubuntu(self, all_workflows):
        for path, data in all_workflows:
            for job_name, job_def in data.get("jobs", {}).items():
                runs_on = job_def.get("runs-on", "")
                assert "ubuntu" in runs_on, (
                    f"{path.name} job '{job_name}' should run on ubuntu, got '{runs_on}'"
                )

    def test_all_jobs_have_steps(self, all_workflows):
        for path, data in all_workflows:
            for job_name, job_def in data.get("jobs", {}).items():
                steps = job_def.get("steps")
                assert isinstance(steps, list) and len(steps) > 0, (
                    f"{path.name} job '{job_name}' must have at least one step"
                )

    def test_all_steps_have_name_or_run(self, all_workflows):
        for path, data in all_workflows:
            for job_name, job_def in data.get("jobs", {}).items():
                for i, step in enumerate(job_def.get("steps", [])):
                    has_run = "run" in step
                    has_uses = "uses" in step
                    assert has_run or has_uses, (
                        f"{path.name} job '{job_name}' step {i} has neither 'run' nor 'uses'"
                    )
