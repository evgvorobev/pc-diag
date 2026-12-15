"""Тесты детерминированных правил diag.rules.

rules.check(data) — чистая функция: dict с собранными данными -> list[dict]
находок. Обращений к Windows API внутри нет, поэтому тесты идут на любой ОС.
"""
import pytest

from diag.rules import ON_DEMAND_OK, check


REQUIRED_KEYS = {"severity", "title", "detail", "suggest"}


def _data(**overrides):
    """Пустой снимок системы + переопределения для конкретного теста."""
    base = {
        "system": {},
        "load": {},
        "disks": [],
        "disk_health": [],
        "processes": {},
        "event_errors": [],
        "startup": [],
        "network": {},
        "services": [],
        "folder_sizes": [],
    }
    base.update(overrides)
    return base


def _titles(findings):
    return [f["title"] for f in findings]


def test_empty_snapshot_has_no_findings():
    assert check(_data()) == []


def test_every_finding_has_required_fields():
    data = _data(
        load={"ram_percent": 95, "cpu_percent": 95, "ram_used_gb": 15.0},
        system={"ram_total_gb": 16.0},
        disks=[{"mount": "C:\\", "percent": 99, "used_gb": 99, "total_gb": 100}],
    )
    findings = check(data)
    assert findings
    for f in findings:
        assert REQUIRED_KEYS <= set(f)
        assert f["severity"] in {"high", "medium", "low"}
        assert all(isinstance(f[k], str) and f[k] for k in REQUIRED_KEYS)


# ── RAM / CPU ────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "ram_pct, expected",
    [(79, None), (80, "medium"), (89, "medium"), (90, "high"), (100, "high")],
)
def test_ram_thresholds(ram_pct, expected):
    findings = check(_data(
        load={"ram_percent": ram_pct, "ram_used_gb": 12.0},
        system={"ram_total_gb": 16.0},
    ))
    if expected is None:
        assert findings == []
    else:
        assert len(findings) == 1
        assert findings[0]["severity"] == expected


@pytest.mark.parametrize(
    "cpu_pct, expected",
    [(69, None), (70, "medium"), (89, "medium"), (90, "high"), (100, "high")],
)
def test_cpu_thresholds(cpu_pct, expected):
    findings = check(_data(load={"cpu_percent": cpu_pct}))
    if expected is None:
        assert findings == []
    else:
        assert len(findings) == 1
        assert findings[0]["severity"] == expected


# ── Диски ────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "percent, expected",
    [(84, None), (85, "medium"), (94, "medium"), (95, "high"), (100, "high")],
)
def test_disk_fill_thresholds(percent, expected):
    disk = {"mount": "C:\\", "percent": percent, "used_gb": 90, "total_gb": 100}
    findings = check(_data(disks=[disk]))
    if expected is None:
        assert findings == []
    else:
        assert len(findings) == 1
        assert findings[0]["severity"] == expected
        assert "C:\\" in findings[0]["title"]


def test_predict_failure_is_high():
    dh = {"model": "ADATA SU650", "device_id": "0", "predict_failure": True}
    findings = check(_data(disk_health=[dh]))
    assert _titles(findings) == ["Disk ADATA SU650 predicts failure"]
    assert findings[0]["severity"] == "high"


@pytest.mark.parametrize("status", ["Healthy", "OK", "Unknown", "unknown", ""])
def test_normal_health_status_is_silent(status):
    dh = {"model": "ADATA SU650", "device_id": "0", "health_status": status}
    assert check(_data(disk_health=[dh])) == []


@pytest.mark.parametrize("status", ["Warning", "Unhealthy", "Bad"])
def test_bad_health_status_is_high(status):
    dh = {"model": "ADATA SU650", "device_id": "0", "health_status": status}
    findings = check(_data(disk_health=[dh]))
    assert len(findings) == 1
    assert findings[0]["severity"] == "high"


@pytest.mark.parametrize(
    "wear, expected",
    [(None, None), (0, None), (49, None), (50, "medium"), (79, "medium"),
     (80, "high"), (99, "high")],
)
def test_ssd_wear_thresholds(wear, expected):
    dh = {"model": "ADATA SU650NS38", "device_id": "1", "wear": wear}
    findings = check(_data(disk_health=[dh]))
    if expected is None:
        assert findings == []
    else:
        assert len(findings) == 1
        assert findings[0]["severity"] == expected
        assert f"{wear}%" in findings[0]["title"]


@pytest.mark.parametrize("read_err, write_err", [(1, 0), (0, 1), (5, 5)])
def test_uncorrected_errors_are_high(read_err, write_err):
    dh = {
        "model": "ADATA SU650", "device_id": "0",
        "read_errors_uncorrected": read_err,
        "write_errors_uncorrected": write_err,
    }
    findings = check(_data(disk_health=[dh]))
    assert _titles(findings) == ["Disk ADATA SU650: uncorrected errors"]
    assert findings[0]["severity"] == "high"


# ── Процессы ─────────────────────────────────────────────────────────────


def test_heavy_process_over_2gb_is_medium():
    procs = {"top_ram": [{"name": "Code.exe", "pid": 42, "ram_mb": 2001}]}
    findings = check(_data(processes=procs))
    assert len(findings) == 1
    assert findings[0]["severity"] == "medium"
    assert "Code.exe" in findings[0]["title"]


def test_process_at_2gb_is_ignored():
    procs = {"top_ram": [{"name": "Code.exe", "pid": 42, "ram_mb": 2000}]}
    assert check(_data(processes=procs)) == []


def test_only_first_three_processes_are_checked():
    procs = {"top_ram": [
        {"name": "a.exe", "pid": 1, "ram_mb": 100},
        {"name": "b.exe", "pid": 2, "ram_mb": 100},
        {"name": "c.exe", "pid": 3, "ram_mb": 100},
        {"name": "big.exe", "pid": 4, "ram_mb": 9000},
    ]}
    assert check(_data(processes=procs)) == []


# ── Event Log / автозагрузка ─────────────────────────────────────────────


@pytest.mark.parametrize(
    "count, expected",
    [(0, None), (2, None), (3, "low"), (9, "low"), (10, "medium"), (50, "medium")],
)
def test_event_log_thresholds(count, expected):
    findings = check(_data(event_errors=[{} for _ in range(count)]))
    if expected is None:
        assert findings == []
    else:
        assert len(findings) == 1
        assert findings[0]["severity"] == expected


@pytest.mark.parametrize(
    "count, expected",
    [(0, None), (15, None), (16, "low")],
)
def test_startup_bloat_threshold(count, expected):
    findings = check(_data(startup=[{} for _ in range(count)]))
    if expected is None:
        assert findings == []
    else:
        assert len(findings) == 1
        assert findings[0]["severity"] == "low"


# ── Сеть ─────────────────────────────────────────────────────────────────


def test_gateway_unreachable_is_high_internet_ok():
    network = {
        "gateway": "192.168.0.1",
        "pings": [
            {"host": "192.168.0.1", "ok": False},
            {"host": "8.8.8.8", "ok": True, "loss_pct": 0, "avg_ms": 20},
        ],
    }
    findings = check(_data(network=network))
    assert _titles(findings) == ["Gateway is unreachable"]
    assert findings[0]["severity"] == "high"


@pytest.mark.parametrize(
    "loss_pct, expected",
    [(0, None), (20, None), (21, "medium"), (100, "medium")],
)
def test_gateway_packet_loss_threshold(loss_pct, expected):
    network = {
        "gateway": "192.168.0.1",
        "pings": [
            {"host": "192.168.0.1", "ok": True, "loss_pct": loss_pct, "avg_ms": 5},
            {"host": "8.8.8.8", "ok": True, "loss_pct": 0, "avg_ms": 20},
        ],
    }
    findings = check(_data(network=network))
    if expected is None:
        assert findings == []
    else:
        assert len(findings) == 1
        assert findings[0]["severity"] == expected
        assert "gateway" in findings[0]["title"]


def test_internet_unreachable_is_high():
    network = {
        "gateway": "192.168.0.1",
        "pings": [
            {"host": "192.168.0.1", "ok": True, "loss_pct": 0, "avg_ms": 5},
            {"host": "8.8.8.8", "ok": False},
        ],
    }
    findings = check(_data(network=network))
    assert _titles(findings) == ["Internet is unreachable (8.8.8.8)"]


@pytest.mark.parametrize(
    "loss_pct, expected",
    [(0, None), (20, None), (21, "medium")],
)
def test_internet_packet_loss_threshold(loss_pct, expected):
    network = {
        "gateway": "192.168.0.1",
        "pings": [
            {"host": "192.168.0.1", "ok": True, "loss_pct": 0, "avg_ms": 5},
            {"host": "8.8.8.8", "ok": True, "loss_pct": loss_pct, "avg_ms": 40},
        ],
    }
    findings = check(_data(network=network))
    if expected is None:
        assert findings == []
    else:
        assert len(findings) == 1
        assert findings[0]["severity"] == expected
        assert "internet" in findings[0]["title"]


# ── Службы ───────────────────────────────────────────────────────────────


def test_on_demand_services_are_filtered_out():
    services = [{"name": name} for name in sorted(ON_DEMAND_OK)]
    assert check(_data(services=services)) == []


@pytest.mark.parametrize(
    "count, expected",
    [(1, "low"), (2, "low"), (3, "medium"), (10, "medium")],
)
def test_stopped_auto_services_thresholds(count, expected):
    services = [{"name": f"svc{i}"} for i in range(count)]
    findings = check(_data(services=services))
    assert len(findings) == 1
    assert findings[0]["severity"] == expected


def test_on_demand_services_do_not_count_towards_threshold():
    services = [{"name": "wsearch"}, {"name": "bits"}, {"name": "realsvc"}]
    findings = check(_data(services=services))
    assert len(findings) == 1
    assert findings[0]["severity"] == "low"
    assert "realsvc" in findings[0]["detail"]


# ── Папки ────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "gb, expected",
    [(4.9, None), (5, "medium"), (12.5, "medium")],
)
def test_large_folder_threshold(gb, expected):
    folders = [{"name": "Downloads", "gb": gb}]
    findings = check(_data(folder_sizes=folders))
    if expected is None:
        assert findings == []
    else:
        assert len(findings) == 1
        assert findings[0]["severity"] == expected
        assert "Downloads" in findings[0]["detail"]
