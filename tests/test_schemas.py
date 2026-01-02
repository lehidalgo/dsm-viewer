"""Tests for DSM Viewer schema models."""

import pytest
from pydantic import ValidationError

from dsm_viewer.schemas.models import (
    CostingConfig,
    CostingCostsConfig,
    CostingPricingConfig,
    CostingTeamConfig,
    CostingThresholdsConfig,
    DataSourceConfig,
    ServerConfig,
    ViewerConfig,
)


class TestCostingTeamConfig:
    """Tests for CostingTeamConfig model."""

    def test_default_values(self) -> None:
        """Test default configuration values."""
        config = CostingTeamConfig()
        assert config.devs == 3
        assert config.hours_per_week_per_dev == 20.0
        assert config.focus_factor == 0.65

    def test_custom_values(self) -> None:
        """Test custom configuration values."""
        config = CostingTeamConfig(devs=5, hours_per_week_per_dev=40.0, focus_factor=0.8)
        assert config.devs == 5
        assert config.hours_per_week_per_dev == 40.0
        assert config.focus_factor == 0.8

    def test_invalid_devs_zero(self) -> None:
        """Test validation rejects zero developers."""
        with pytest.raises(ValidationError):
            CostingTeamConfig(devs=0)

    def test_invalid_devs_negative(self) -> None:
        """Test validation rejects negative developers."""
        with pytest.raises(ValidationError):
            CostingTeamConfig(devs=-1)


class TestCostingCostsConfig:
    """Tests for CostingCostsConfig model."""

    def test_default_values(self) -> None:
        """Test default configuration values."""
        config = CostingCostsConfig()
        assert config.labor_rate_per_hour == 10.36
        assert config.fixed_monthly == 700.0

    def test_invalid_negative_labor_rate(self) -> None:
        """Test validation rejects negative labor rate."""
        with pytest.raises(ValidationError):
            CostingCostsConfig(labor_rate_per_hour=-10.0)

    def test_invalid_negative_fixed_monthly(self) -> None:
        """Test validation rejects negative fixed monthly cost."""
        with pytest.raises(ValidationError):
            CostingCostsConfig(fixed_monthly=-100.0)


class TestCostingPricingConfig:
    """Tests for CostingPricingConfig model."""

    def test_default_values(self) -> None:
        """Test default configuration values."""
        config = CostingPricingConfig()
        assert config.market_rate == 67.0
        assert config.discount_tiers == [0, 20, 40, 60, 70, 80, 85]
        assert config.target_margin == 0.30
        assert config.max_loss_risk == 0.05

    def test_invalid_zero_market_rate(self) -> None:
        """Test validation rejects zero market rate."""
        with pytest.raises(ValidationError):
            CostingPricingConfig(market_rate=0.0)

    def test_invalid_negative_market_rate(self) -> None:
        """Test validation rejects negative market rate."""
        with pytest.raises(ValidationError):
            CostingPricingConfig(market_rate=-50.0)


class TestCostingThresholdsConfig:
    """Tests for CostingThresholdsConfig model."""

    def test_default_values(self) -> None:
        """Test default configuration values."""
        config = CostingThresholdsConfig()
        assert config.safe_probability == 0.85

    def test_invalid_probability_zero(self) -> None:
        """Test validation rejects zero probability."""
        with pytest.raises(ValidationError):
            CostingThresholdsConfig(safe_probability=0.0)

    def test_invalid_probability_one(self) -> None:
        """Test validation rejects probability of 1."""
        with pytest.raises(ValidationError):
            CostingThresholdsConfig(safe_probability=1.0)

    def test_invalid_probability_above_one(self) -> None:
        """Test validation rejects probability above 1."""
        with pytest.raises(ValidationError):
            CostingThresholdsConfig(safe_probability=1.5)


class TestCostingConfig:
    """Tests for CostingConfig model."""

    def test_default_values(self) -> None:
        """Test default nested configuration."""
        config = CostingConfig()
        assert isinstance(config.team, CostingTeamConfig)
        assert isinstance(config.costs, CostingCostsConfig)
        assert isinstance(config.pricing, CostingPricingConfig)
        assert isinstance(config.thresholds, CostingThresholdsConfig)


class TestDataSourceConfig:
    """Tests for DataSourceConfig model."""

    def test_default_values(self) -> None:
        """Test default data source configuration."""
        config = DataSourceConfig()
        assert config.type == "local"
        assert config.local_path is None
        assert config.gdrive_folder_id is None

    def test_local_source(self) -> None:
        """Test local data source configuration."""
        config = DataSourceConfig(type="local", local_path="/path/to/data")
        assert config.type == "local"
        assert config.local_path == "/path/to/data"

    def test_gdrive_source(self) -> None:
        """Test Google Drive data source configuration."""
        config = DataSourceConfig(type="gdrive", gdrive_folder_id="abc123")
        assert config.type == "gdrive"
        assert config.gdrive_folder_id == "abc123"


class TestServerConfig:
    """Tests for ServerConfig model."""

    def test_default_values(self) -> None:
        """Test default server configuration."""
        config = ServerConfig()
        assert config.host == "127.0.0.1"
        assert config.port == 8000
        assert config.reload is False

    def test_custom_values(self) -> None:
        """Test custom server configuration."""
        config = ServerConfig(host="0.0.0.0", port=3000, reload=True)
        assert config.host == "0.0.0.0"
        assert config.port == 3000
        assert config.reload is True


class TestViewerConfig:
    """Tests for ViewerConfig model."""

    def test_default_values(self) -> None:
        """Test default viewer configuration."""
        config = ViewerConfig()
        assert isinstance(config.data_source, DataSourceConfig)
        assert isinstance(config.costing, CostingConfig)
        assert isinstance(config.server, ServerConfig)
