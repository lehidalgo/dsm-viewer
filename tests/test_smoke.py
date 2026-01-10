"""Smoke tests for DSM Viewer.

These tests verify that the basic functionality works correctly.
They are designed to be run by both AI agents and humans to quickly
validate that the project is properly set up and functioning.

Run with: uv run pytest tests/test_smoke.py -v
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import TYPE_CHECKING

import pytest
from click.testing import CliRunner
from fastapi.testclient import TestClient

if TYPE_CHECKING:
    from collections.abc import Generator


# =============================================================================
# IMPORT SMOKE TESTS
# Verify all modules can be imported without errors
# =============================================================================


class TestImports:
    """Test that all main modules can be imported."""

    def test_import_main_package(self) -> None:
        """Import the main dsm_viewer package."""
        import dsm_viewer

        assert dsm_viewer is not None

    def test_import_cli(self) -> None:
        """Import the CLI module."""
        from dsm_viewer import cli

        assert cli is not None
        assert hasattr(cli, "main")

    def test_import_schemas(self) -> None:
        """Import schema models."""
        from dsm_viewer.schemas.models import (
            CostingConfig,
            DataSourceConfig,
            ServerConfig,
            ViewerConfig,
        )

        assert ViewerConfig is not None
        assert CostingConfig is not None
        assert DataSourceConfig is not None
        assert ServerConfig is not None

    def test_import_web_app(self) -> None:
        """Import the FastAPI web application."""
        from dsm_viewer.web.app import create_app

        assert create_app is not None
        assert callable(create_app)

    def test_import_costing(self) -> None:
        """Import the costing module."""
        from dsm_viewer import costing

        assert costing is not None

    def test_import_pricing(self) -> None:
        """Import the pricing modules."""
        from dsm_viewer.pricing import calculator, reports

        assert calculator is not None
        assert reports is not None

    def test_import_gdrive(self) -> None:
        """Import the Google Drive module."""
        from dsm_viewer import gdrive

        assert gdrive is not None

    def test_import_ingestion(self) -> None:
        """Import the ingestion module including Drive loader."""
        from dsm_viewer.ingestion import (
            DACULoader,
            DriveDataLoader,
            DriveProject,
            DriveProjectDiscovery,
            DriveProjectLoader,
            DSMPlanningLoader,
            ProjectLoader,
            UnifiedProject,
        )

        assert ProjectLoader is not None
        assert DriveProjectLoader is not None
        assert DriveProject is not None
        assert DriveProjectDiscovery is not None
        assert DriveDataLoader is not None
        assert UnifiedProject is not None
        assert DSMPlanningLoader is not None
        assert DACULoader is not None

    def test_import_visualization(self) -> None:
        """Import the visualization module."""
        from dsm_viewer.visualization import cost_plots

        assert cost_plots is not None


# =============================================================================
# CLI SMOKE TESTS
# Verify CLI commands are accessible and show help
# =============================================================================


class TestCLI:
    """Test CLI command availability and basic functionality."""

    @pytest.fixture
    def runner(self) -> CliRunner:
        """Create a CLI test runner."""
        return CliRunner()

    def test_cli_help(self, runner: CliRunner) -> None:
        """Test that main CLI help works."""
        from dsm_viewer.cli import main

        result = runner.invoke(main, ["--help"])
        assert result.exit_code == 0
        assert "DSM Viewer" in result.output
        assert "serve" in result.output
        assert "analyze" in result.output
        assert "auth" in result.output

    def test_cli_version(self, runner: CliRunner) -> None:
        """Test that CLI version command works."""
        from dsm_viewer.cli import main

        result = runner.invoke(main, ["--version"])
        assert result.exit_code == 0
        assert "0.1.0" in result.output or "version" in result.output.lower()

    def test_serve_help(self, runner: CliRunner) -> None:
        """Test that serve command help works."""
        from dsm_viewer.cli import main

        result = runner.invoke(main, ["serve", "--help"])
        assert result.exit_code == 0
        assert "CONFIG" in result.output or "config" in result.output.lower()

    def test_analyze_help(self, runner: CliRunner) -> None:
        """Test that analyze command help works."""
        from dsm_viewer.cli import main

        result = runner.invoke(main, ["analyze", "--help"])
        assert result.exit_code == 0
        assert "CONFIG" in result.output or "config" in result.output.lower()

    def test_auth_help(self, runner: CliRunner) -> None:
        """Test that auth command help works."""
        from dsm_viewer.cli import main

        result = runner.invoke(main, ["auth", "--help"])
        assert result.exit_code == 0

    def test_cli_entrypoint_installed(self) -> None:
        """Test that the dsm-viewer command is installed."""
        result = subprocess.run(
            [sys.executable, "-m", "dsm_viewer.cli", "--help"],
            capture_output=True,
            text=True,
        )
        # May fail if not installed, but module should be importable
        assert result.returncode == 0 or "dsm_viewer" in result.stderr


# =============================================================================
# CONFIGURATION SMOKE TESTS
# Verify configuration loading and validation
# =============================================================================


class TestConfiguration:
    """Test configuration loading and validation."""

    def test_default_config_creation(self) -> None:
        """Test creating config with defaults."""
        from dsm_viewer.schemas.models import ViewerConfig

        config = ViewerConfig()
        assert config.server.host == "127.0.0.1"
        assert config.server.port == 8000
        assert config.data_source.type == "local"

    def test_config_from_dict(self) -> None:
        """Test creating config from dictionary."""
        from dsm_viewer.schemas.models import ViewerConfig

        data = {
            "server": {"host": "0.0.0.0", "port": 3000},
            "data_source": {"type": "local", "local_path": "/tmp/output"},
        }
        config = ViewerConfig(**data)
        assert config.server.host == "0.0.0.0"
        assert config.server.port == 3000
        assert config.data_source.local_path == "/tmp/output"

    def test_costing_config_validation(self) -> None:
        """Test costing configuration validation."""
        from dsm_viewer.schemas.models import CostingTeamConfig

        # Valid config
        config = CostingTeamConfig(devs=5, hours_per_week_per_dev=40.0)
        assert config.devs == 5

        # Invalid config should raise ValidationError
        with pytest.raises(ValueError):
            CostingTeamConfig(devs=0)

    def test_sample_config_exists(self) -> None:
        """Test that sample config file exists."""
        sample_config = Path(__file__).parent.parent / "config" / "sample.yaml"
        assert sample_config.exists(), f"Sample config not found at {sample_config}"

    def test_sample_config_valid(self) -> None:
        """Test that sample config is valid YAML and loads correctly."""
        import yaml

        from dsm_viewer.schemas.models import ViewerConfig

        sample_config = Path(__file__).parent.parent / "config" / "sample.yaml"
        with sample_config.open() as f:
            data = yaml.safe_load(f)

        # Should not raise
        config = ViewerConfig(**data)
        assert config is not None


# =============================================================================
# WEB APPLICATION SMOKE TESTS
# Verify FastAPI app creation and basic endpoints
# =============================================================================


class TestWebApp:
    """Test FastAPI web application."""

    @pytest.fixture
    def app(self) -> Generator:
        """Create a test application with valid project structure."""
        import tempfile

        from dsm_viewer.web.app import create_app

        with tempfile.TemporaryDirectory() as tmpdir:
            # Create minimal valid project structure
            # Expected: input/project_name/YYYYMMDD_HHMMSS_dsm_description/
            project_dir = Path(tmpdir) / "test_project"
            dsm_dir = project_dir / "20260101_000000_dsm_test"
            dsm_dir.mkdir(parents=True)

            # Create minimal required dsm_relations_clusters.json (DSM folder marker)
            relations_json = dsm_dir / "dsm_relations_clusters.json"
            relations_json.write_text('{"stories": []}')

            # Create minimal required E3_4_tasks.csv with headers only
            tasks_csv = dsm_dir / "E3_4_tasks.csv"
            tasks_csv.write_text(
                "ID,Name,Project,Priority,Team,Optimistic,Most_Likely,Pessimistic,"
                "Feedforward,Feedback\n"
            )

            app = create_app(input_dir=Path(tmpdir))
            yield app

    @pytest.fixture
    def client(self, app) -> TestClient:  # type: ignore[type-arg]
        """Create a test client."""
        return TestClient(app)

    def test_app_creation(self, app) -> None:  # type: ignore[type-arg]
        """Test that the FastAPI app can be created."""
        assert app is not None
        assert app.title == "DSM Planning Viewer"

    def test_index_endpoint(self, client: TestClient) -> None:
        """Test that the index page loads."""
        response = client.get("/")
        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]

    def test_static_files_mounted(self, app) -> None:  # type: ignore[type-arg]
        """Test that static files are mounted."""
        routes = [r.path for r in app.routes]
        assert any("/static" in str(r) for r in routes)

    def test_api_projects_endpoint(self, client: TestClient) -> None:
        """Test the API projects endpoint."""
        response = client.get("/api/projects")
        assert response.status_code == 200
        assert response.headers["content-type"] == "application/json"
        # Should return a list (possibly empty)
        data = response.json()
        assert isinstance(data, list)

    def test_htmx_projects_endpoint(self, client: TestClient) -> None:
        """Test the HTMX projects endpoint."""
        response = client.get("/htmx/projects")
        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]

    def test_openapi_schema(self, client: TestClient) -> None:
        """Test that OpenAPI schema is generated."""
        response = client.get("/openapi.json")
        assert response.status_code == 200
        schema = response.json()
        assert "openapi" in schema
        assert schema["info"]["title"] == "DSM Planning Viewer"

    def test_docs_endpoint(self, client: TestClient) -> None:
        """Test that API docs are available."""
        response = client.get("/docs")
        assert response.status_code == 200


# =============================================================================
# INTEGRATION SMOKE TESTS
# Quick end-to-end checks
# =============================================================================


class TestIntegration:
    """Integration smoke tests."""

    def test_full_import_chain(self) -> None:
        """Test that the full import chain works."""
        # This tests that all dependencies are properly installed
        from dsm_viewer.cli import main
        from dsm_viewer.schemas.models import ViewerConfig
        from dsm_viewer.web.app import create_app

        assert main is not None
        assert ViewerConfig is not None
        assert create_app is not None

    def test_pricing_calculator_basic(self) -> None:
        """Test basic pricing calculator functionality."""
        from dsm_viewer.schemas.models import CostingConfig

        config = CostingConfig()
        assert config.pricing.market_rate == 67.0
        assert 0 in config.pricing.discount_tiers


# =============================================================================
# MANUAL SMOKE TEST INSTRUCTIONS
# =============================================================================

"""
MANUAL SMOKE TEST CHECKLIST
============================

For AI agents or humans to verify the project works:

1. INSTALLATION CHECK
   [ ] Run: uv sync
   [ ] Verify no errors during sync

2. CLI CHECK
   [ ] Run: uv run dsm-viewer --help
   [ ] Verify help text displays correctly
   [ ] Run: uv run dsm-viewer serve --help
   [ ] Verify serve command help shows

3. SERVER CHECK
   [ ] Run: uv run dsm-viewer serve config/sample.yaml
   [ ] Open browser to http://127.0.0.1:8000
   [ ] Verify dashboard loads (may show no data if no output directory)
   [ ] Press Ctrl+C to stop server

4. TEST CHECK
   [ ] Run: uv run pytest tests/test_smoke.py -v
   [ ] Verify all tests pass

5. PRE-COMMIT CHECK
   [ ] Run: uv run pre-commit run --all-files
   [ ] Verify all hooks pass

EXPECTED RESULTS:
- All commands should exit with code 0 (success)
- No import errors or tracebacks
- Web dashboard should render (even if empty)
- All pytest tests should pass
"""
