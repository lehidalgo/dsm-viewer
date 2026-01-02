"""Pytest configuration and fixtures for DSM Viewer tests."""

import pytest


@pytest.fixture
def sample_execution_data() -> dict:
    """Provide sample execution data for testing."""
    return {
        "name": "test_execution",
        "project": "test_project",
        "timestamp": "2024-01-01T00:00:00",
    }


@pytest.fixture
def sample_cost_data() -> dict:
    """Provide sample cost data for testing."""
    return {
        "total_cost": 1000.0,
        "labor_cost": 600.0,
        "material_cost": 400.0,
        "currency": "USD",
    }
