"""Read-only Grid display; no local database or telemetry calculation."""
from .data import nodes

def fleet_snapshot():
    rows = nodes()
    return dict(source="GRID_V1_LEGACY_DISPLAY", nodes=rows, online=None,
                total=len(rows), database_sizes={"state":"NOT_EXPOSED_BY_SOURCE"},
                auxiliary_services={"state":"NOT_EXPOSED_BY_SOURCE"})
