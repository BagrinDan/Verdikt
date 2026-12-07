from .finding_row import FindingRow
from .component_stats import ComponentStats


class FindingDetail(FindingRow):
    """Деталь находки: строка списка + то, что нужно панели справа."""

    cwe: str = ""
    advice: str = ""
    code: str = ""
    stats: ComponentStats = ComponentStats()
