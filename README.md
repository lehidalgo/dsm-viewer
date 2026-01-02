# DSM Viewer

Web dashboard and cost/pricing analysis for DSM Planning simulation results.

## Installation

```bash
uv sync
```

## Usage

```bash
dsm-viewer config.yaml
```

This starts the web dashboard using settings from the config file.

### Run cost analysis only

```bash
dsm-viewer config.yaml --analyze-only
```

## Configuration

Create a YAML config file (see `config/sample.yaml` for a complete example):

```yaml
data_source:
  type: local
  local_path: ./output

server:
  port: 8080

costing:
  team:
    devs: 3
  costs:
    labor_rate_per_hour: 10.36
```

### Data Sources

**Local filesystem:**
```yaml
data_source:
  type: local
  local_path: /path/to/simulation/output
```

**Google Drive:**
```yaml
data_source:
  type: gdrive
  gdrive_folder_id: "1abc..."
```

For Google Drive:
1. Create OAuth credentials in Google Cloud Console
2. Download `client_secrets.json` to `~/.config/dsm-viewer/`
3. Run `dsm-viewer` - browser opens for authentication
