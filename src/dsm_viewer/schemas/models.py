"""Schema models for DSM Viewer cost and pricing analysis."""

from __future__ import annotations

from pydantic import BaseModel, Field, field_validator


class CostingTeamConfig(BaseModel):
    """Team capacity configuration for cost estimation."""

    devs: int = Field(3, description="Number of developers on the team")
    hours_per_week_per_dev: float = Field(
        20.0,
        description="Maximum billable hours per developer per week (typical: 20-40)",
    )
    focus_factor: float = Field(
        0.65,
        description="Productive work ratio (0.5=high overhead, 0.9=minimal overhead)",
    )

    @field_validator("devs")
    @classmethod
    def validate_devs(cls, v: int) -> int:
        """Validate team size."""
        if v < 1:
            raise ValueError("Team must have at least 1 developer")
        return v


class CostingCostsConfig(BaseModel):
    """Cost structure configuration."""

    labor_rate_per_hour: float = Field(
        10.36,
        description="Minimum internal labor rate (EUR/hour) - cost floor",
    )
    fixed_monthly: float = Field(
        700.0,
        description="Total fixed monthly costs (EUR) - cloud tools, infra, subscriptions",
    )

    @field_validator("labor_rate_per_hour", "fixed_monthly")
    @classmethod
    def validate_positive(cls, v: float) -> float:
        """Validate costs are non-negative."""
        if v < 0:
            raise ValueError("Cost values must be non-negative")
        return v


class CostingPricingConfig(BaseModel):
    """Pricing strategy configuration."""

    market_rate: float = Field(
        67.0,
        description="Reference market rate (EUR/hour) at 0% discount",
    )
    discount_tiers: list[int] = Field(
        [0, 20, 40, 60, 70, 80, 85],
        description="Discount tiers to analyze (as percentages 0-100)",
    )
    target_margin: float = Field(
        0.30,
        description="Target profit margin (0-1)",
    )
    max_loss_risk: float = Field(
        0.05,
        description="Maximum acceptable loss risk (0-1)",
    )

    @field_validator("market_rate")
    @classmethod
    def validate_market_rate(cls, v: float) -> float:
        """Validate market rate is positive."""
        if v <= 0:
            raise ValueError("Market rate must be positive")
        return v


class CostingThresholdsConfig(BaseModel):
    """Risk and threshold configuration."""

    safe_probability: float = Field(
        0.85,
        description="Probability threshold for 'safe' discount (0.85 = 85%)",
    )

    @field_validator("safe_probability")
    @classmethod
    def validate_safe_probability(cls, v: float) -> float:
        """Validate probability is between 0 and 1."""
        if not 0 < v < 1:
            raise ValueError("Safe probability must be between 0 and 1 (exclusive)")
        return v


class CostingConfig(BaseModel):
    """Complete cost estimation configuration."""

    team: CostingTeamConfig = Field(default_factory=CostingTeamConfig)
    costs: CostingCostsConfig = Field(default_factory=CostingCostsConfig)
    pricing: CostingPricingConfig = Field(default_factory=CostingPricingConfig)
    thresholds: CostingThresholdsConfig = Field(default_factory=CostingThresholdsConfig)


class DataSourceConfig(BaseModel):
    """Data source configuration for the viewer."""

    type: str = Field("local", description="Data source type: 'local' or 'gdrive'")
    local_path: str | None = Field(None, description="Local path to output directory")
    gdrive_folder_id: str | None = Field(
        None,
        description="Google Drive folder ID (requires ADC: gcloud auth application-default login)",
    )


class ServerConfig(BaseModel):
    """Web server configuration."""

    host: str = Field("127.0.0.1", description="Host to bind to")
    port: int = Field(8000, description="Port to bind to")
    reload: bool = Field(False, description="Enable auto-reload for development")


class ViewerConfig(BaseModel):
    """Main configuration for DSM Viewer."""

    data_source: DataSourceConfig = Field(default_factory=lambda: DataSourceConfig())
    costing: CostingConfig = Field(default_factory=lambda: CostingConfig())
    server: ServerConfig = Field(default_factory=lambda: ServerConfig())
