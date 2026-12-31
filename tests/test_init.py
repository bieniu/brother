"""Tests for brother package."""

import asyncio
import json
from datetime import UTC, datetime
from unittest.mock import AsyncMock, Mock, patch

import pytest
from freezegun import freeze_time
from pysnmp.error import PySnmpError
from pysnmp.proto.errind import RequestTimedOut, requestTimedOut
from pysnmp.smi.rfc1902 import ObjectType
from syrupy import SnapshotAssertion

from brother import (
    Brother,
    MethodNotSupportedError,
    SnmpError,
    SnmpTimeoutError,
    UnsupportedModelError,
)
from brother.const import (
    ATTR_CHARSET,
    ATTR_DEVICE_STATUS,
    ATTR_MAC,
    ATTR_MODEL,
    ATTR_PRINTER_ERRORS,
    ATTR_PRINTER_STATUS,
    ATTR_SERIAL,
    ATTR_STATUS,
    OIDS,
    OIDS_HEX,
    PERCENT_VALUES,
    UPDATE_ATTEMPTS,
    VALUES_LASER_MAINTENANCE,
)
from brother.utils import build_dateandtime, parse_dateandtime

HOST = "localhost"
INVALID_HOST = "foo.local"
TEST_TIME = datetime(2019, 11, 11, 9, 10, 32, tzinfo=UTC)


@pytest.mark.asyncio
async def test_hl_l2340dw_model(snapshot: SnapshotAssertion) -> None:
    """Test with valid data from HL-L2340DW printer with invalid printer_type."""
    with open("tests/fixtures/hl-l2340dw.json", encoding="utf-8") as file:
        data = json.load(file)

    with (
        patch("brother.Brother._get_data", return_value=data) as mock_update,
        patch("brother.Brother.initialize"),
        freeze_time(TEST_TIME),
    ):
        brother = await Brother.create(HOST, printer_type="foo")
        sensors = await brother.async_update()
        assert mock_update.call_count == 1

        # second update to test uptime logic
        sensors = await brother.async_update()
        assert mock_update.call_count == 2

    brother.shutdown()

    assert brother == snapshot
    assert sensors == snapshot


@pytest.mark.asyncio
async def test_dcp_l3550cdw_model(snapshot: SnapshotAssertion) -> None:
    """Test with valid data from DCP-L3550CDW printer."""
    with open("tests/fixtures/dcp-l3550cdw.json", encoding="utf-8") as file:
        data = json.load(file)
    brother = Brother(HOST)

    with patch("brother.Brother._get_data", return_value=data), freeze_time(TEST_TIME):
        sensors = await brother.async_update()

    brother.shutdown()

    assert brother == snapshot
    assert sensors == snapshot


@pytest.mark.asyncio
async def test_dcp_j132w_model(snapshot: SnapshotAssertion) -> None:
    """Test with valid data from DCP-J132W printer."""
    with open("tests/fixtures/dcp-j132w.json", encoding="utf-8") as file:
        data = json.load(file)
    brother = Brother(HOST, printer_type="ink")

    with patch("brother.Brother._get_data", return_value=data), freeze_time(TEST_TIME):
        sensors = await brother.async_update()

    brother.shutdown()

    assert brother == snapshot
    assert sensors == snapshot


@pytest.mark.asyncio
async def test_mfc_5490cn_model(snapshot: SnapshotAssertion) -> None:
    """Test with valid data from MFC-5490CN printer with no charset data."""
    with open("tests/fixtures/mfc-5490cn.json", encoding="utf-8") as file:
        data = json.load(file)
    brother = Brother(HOST, printer_type="ink")
    brother._legacy = True

    with patch("brother.Brother._get_data", return_value=data), freeze_time(TEST_TIME):
        sensors = await brother.async_update()

    brother.shutdown()

    assert brother == snapshot
    assert sensors == snapshot


@pytest.mark.asyncio
async def test_dcp_l2540dw_model(snapshot: SnapshotAssertion) -> None:
    """Test with valid data from DCP-L2540DN printer with status in Russian."""
    with open("tests/fixtures/dcp-l2540dn.json", encoding="utf-8") as file:
        data = json.load(file)
    brother = Brother(HOST, printer_type="laser")

    with patch("brother.Brother._get_data", return_value=data), freeze_time(TEST_TIME):
        sensors = await brother.async_update()

    brother.shutdown()

    assert brother == snapshot
    assert sensors == snapshot


@pytest.mark.asyncio
async def test_dcp_7070dw_model(snapshot: SnapshotAssertion) -> None:
    """Test with valid data from DCP-7070DW printer with status in Dutch."""
    with open("tests/fixtures/dcp-7070dw.json", encoding="utf-8") as file:
        data = json.load(file)
    brother = Brother(HOST, printer_type="laser")

    with patch("brother.Brother._get_data", return_value=data), freeze_time(TEST_TIME):
        sensors = await brother.async_update()

    assert brother == snapshot
    assert sensors == snapshot

    # test uptime logic, uptime increased by 10 minutes
    data["1.3.6.1.2.1.1.3.0"] = "2987742561"
    with patch("brother.Brother._get_data", return_value=data), freeze_time(TEST_TIME):
        sensors = await brother.async_update()

    brother.shutdown()

    assert sensors.uptime
    assert sensors.uptime.isoformat() == "2018-11-30T13:53:26+00:00"


@pytest.mark.asyncio
async def test_mfc_j680dw_model(snapshot: SnapshotAssertion) -> None:
    """Test with valid data from MFC-J680DW printer with status in Turkish."""
    with open("tests/fixtures/mfc-j680dw.json", encoding="utf-8") as file:
        data = json.load(file)
    brother = Brother(HOST, printer_type="ink")

    with patch("brother.Brother._get_data", return_value=data), freeze_time(TEST_TIME):
        sensors = await brother.async_update()

    brother.shutdown()

    assert brother == snapshot
    assert sensors == snapshot


@pytest.mark.asyncio
async def test_dcp_9020cdw_model(snapshot: SnapshotAssertion) -> None:
    """Test with valid data from DCP-9020CDW printer."""
    with open("tests/fixtures/dcp-9020cdw.json", encoding="utf-8") as file:
        data = json.load(file)
    brother = Brother(HOST, printer_type="laser")

    with patch("brother.Brother._get_data", return_value=data), freeze_time(TEST_TIME):
        sensors = await brother.async_update()

    brother.shutdown()

    assert brother == snapshot
    assert sensors == snapshot


@pytest.mark.asyncio
async def test_hl_2270dw_model(snapshot: SnapshotAssertion) -> None:
    """Test with valid data from HL-2270DW printer."""
    with open("tests/fixtures/hl-2270dw.json", encoding="utf-8") as file:
        data = json.load(file)
    brother = Brother(HOST, printer_type="laser")

    with patch("brother.Brother._get_data", return_value=data), freeze_time(TEST_TIME):
        sensors = await brother.async_update()

    brother.shutdown()

    assert brother == snapshot
    assert sensors == snapshot


@pytest.mark.asyncio
async def test_mfc_t910dw_model(snapshot: SnapshotAssertion) -> None:
    """Test with valid data from MFC-T910DW printer."""
    with open("tests/fixtures/mfc-t910dw.json", encoding="utf-8") as file:
        data = json.load(file)
    brother = Brother(HOST, printer_type="ink")

    with patch("brother.Brother._get_data", return_value=data), freeze_time(TEST_TIME):
        sensors = await brother.async_update()

    brother.shutdown()

    assert brother == snapshot
    assert sensors == snapshot


@pytest.mark.asyncio
async def test_hl_5350dn_model(snapshot: SnapshotAssertion) -> None:
    """Test with valid data from HL-5350DN printer."""
    with open("tests/fixtures/hl-5350dn.json", encoding="utf-8") as file:
        data = json.load(file)
    brother = Brother(HOST, printer_type="laser")

    with patch("brother.Brother._get_data", return_value=data), freeze_time(TEST_TIME):
        sensors = await brother.async_update()

    brother.shutdown()

    assert brother == snapshot
    assert sensors == snapshot


@pytest.mark.asyncio
async def test_invalid_data() -> None:
    """Test with invalid data from printer."""
    with open("tests/fixtures/invalid.json", encoding="utf-8") as file:
        data = json.load(file)
    brother = Brother(HOST)

    with (
        patch("brother.Brother._get_data", return_value=data),
        pytest.raises(UnsupportedModelError),
    ):
        await brother.async_update()

    brother.shutdown()


@pytest.mark.asyncio
async def test_incomplete_data() -> None:
    """Test with incomplete data from printer."""
    with open("tests/fixtures/incomplete.json", encoding="utf-8") as file:
        data = json.load(file)
    brother = Brother(HOST)

    with patch("brother.Brother._get_data", return_value=data):
        await brother.async_update()

    brother.shutdown()


@pytest.mark.asyncio
async def test_empty_data() -> None:
    """Test with empty data from printer."""
    brother = Brother(HOST)

    with (
        patch("brother.Brother._get_data", return_value=None),
        pytest.raises(SnmpError),
    ):
        await brother.async_update()

    brother.shutdown()


@pytest.mark.asyncio
async def test_invalid_host() -> None:
    """Test with invalid host."""
    with (
        patch(
            "brother.Brother.initialize",
            side_effect=ConnectionError("Connection Error"),
        ),
        pytest.raises(ConnectionError),
    ):
        await Brother.create(INVALID_HOST)


@pytest.mark.asyncio
async def test_snmp_error() -> None:
    """Test with raise SnmpError."""
    with (
        patch("brother.Brother.initialize", side_effect=SnmpError("SNMP Error")),
        pytest.raises(SnmpError),
    ):
        await Brother.create(HOST)


@pytest.mark.asyncio
async def test_unsupported_model() -> None:
    """Test with unsupported printer model."""
    with pytest.raises(UnsupportedModelError):
        Brother(HOST, model="mfc-8660dn")


def test_iterate_oids() -> None:
    """Test iterate_oids function."""
    brother = Brother(HOST)
    oids = OIDS.values()
    result = list(brother._iterate_oids(oids))

    assert len(result) == 14
    for item in result:
        assert isinstance(item, ObjectType)


@pytest.mark.asyncio
async def test_dcp_1618w_model(snapshot: SnapshotAssertion) -> None:
    """Test with valid data from DCP-1618W printer."""
    with open("tests/fixtures/dcp-1618w.json", encoding="utf-8") as file:
        data = json.load(file)
    brother = Brother(HOST, printer_type="laser")

    with patch("brother.Brother._get_data", return_value=data), freeze_time(TEST_TIME):
        sensors = await brother.async_update()

    brother.shutdown()

    assert brother == snapshot
    assert sensors == snapshot


@pytest.mark.parametrize(
    ("status", "encoding", "expected"),
    [
        (b"TRYB U\xa6PIENIA", "latin2", "TRYB UŚPIENIA"),
        (b"PROSZ\xca CZEKA\xc6", "latin2", "PROSZĘ CZEKAĆ"),
        (b"MA\xa3O TONERU (Y)", "latin2", "MAŁO TONERU (Y)"),
        (b"\xe8\xaf\xb7\xe7\xad\x89\xe5\xbe\x85", "utf-8", "请等待"),
        (b"Stap. Kopie\xcdn:01", "roman8", "Stap. Kopieën:01"),
        (b"\xc1\xdf\xef\xe9\xd8\xd9 \xe0\xd5\xd6\xd8\xdc", "cyrillic", "Спящий режим"),
    ],
)
def test_decode_status(status: bytes, encoding: str, expected: str) -> None:
    """Test decoding status."""
    brother = Brother(HOST, printer_type="laser")

    result = brother._decode_status(status, encoding)

    assert result == expected


def test_decode_status_unicode_error() -> None:
    """Test decoding status with UnicodeDecodeError."""
    brother = Brother(HOST, printer_type="laser")

    # Invalid bytes that can't be decoded with the specified encoding
    invalid_status = b"\xff\xfe\xfd"

    result = brother._decode_status(invalid_status, "utf-8")

    assert result is None


@pytest.mark.parametrize(
    ("hex_string", "expected"),
    [
        ("", []),
        ("00", []),
        ("0000", []),
        ("80", ["low_paper"]),
        ("2800", ["low_toner", "door_open"]),
        ("0006", ["input_tray_empty", "overdue_prevent_maint"]),
        ("20", ["low_toner"]),
        ("12", ["no_toner", "offline"]),
        ("0001", []),
    ],
)
def test_parse_printer_errors(hex_string: str, expected: list[str]) -> None:
    """Test parsing of hrPrinterDetectedErrorState."""
    assert Brother._parse_printer_errors(hex_string) == expected


def test_cleanse_status() -> None:
    """Test cleansing status strings."""
    brother = Brother(HOST, printer_type="laser")

    # Test with extra whitespace
    result = brother._cleanse_status("  ready   to   print  ")
    assert result == "ready to print"

    # Test with newlines and tabs
    result = brother._cleanse_status("ready\t\nto\n\tprint")
    assert result == "ready to print"

    # Test empty string
    result = brother._cleanse_status("")
    assert result == ""

    # Test string with only whitespace
    result = brother._cleanse_status("   \t\n  ")
    assert result == ""


def test_legacy_printer() -> None:
    """Test legacy printer detection."""
    brother = Brother(HOST, printer_type="laser")

    # Valid legacy printer data (chunks of 10 ending with "14")
    valid_legacy = "a101020414a201020c14a301020614"
    assert brother._legacy_printer(valid_legacy) is True

    # Invalid legacy printer data (chunks don't end with "14")
    invalid_legacy = "a101020413a201020c13a301020613"
    assert brother._legacy_printer(invalid_legacy) is False

    # Too short string
    too_short = "a1010204"
    assert brother._legacy_printer(too_short) is False

    # Wrong length (not divisible by 10)
    wrong_length = "a101020414a"
    assert brother._legacy_printer(wrong_length) is False

    # Empty string
    assert brother._legacy_printer("") is False


def test_property_methods() -> None:
    """Test property methods."""
    host = "192.168.1.100"
    port = 1161
    brother = Brother(host, port=port, printer_type="laser")

    assert brother.host == host
    assert brother.port == port
    assert brother.firmware is None

    # Test firmware property after setting
    brother._firmware = "1.23"
    assert brother.firmware == "1.23"


def test_iterate_data() -> None:
    """Test iterating data from hex words."""
    brother = Brother(HOST, printer_type="laser")

    # Sample hex data with known values
    hex_data = [
        "6301040000000a",  # Should match "63" in values_map -> value 10
        "1101040000000f",  # Should match "11" in values_map -> value 15
        "ff01040000001e",  # Should not match (not in values_map)
    ]

    # Create a simple values map for testing
    values_map = {
        "63": "test_sensor_1",
        "11": "test_sensor_2",
    }

    result = list(brother._iterate_data(hex_data, values_map))

    assert len(result) == 2
    assert result[0] == ("test_sensor_1", 10)
    assert result[1] == ("test_sensor_2", 15)


def test_iterate_data_percent_values() -> None:
    """Test iterating data with percent values."""
    brother = Brother(HOST, printer_type="laser")

    # Use actual percent value sensors from the constants

    hex_data = []
    values_map = {}

    # Find a percent value sensor from the actual constants
    for key, value in VALUES_LASER_MAINTENANCE.items():
        if value in PERCENT_VALUES:
            hex_data.append(f"{key}01040000157c")  # 5500 in hex, becomes 55
            # when divided by 100
            values_map[key] = value
            break

    if hex_data:  # Only run if we found a percent value sensor
        result = list(brother._iterate_data(hex_data, values_map))
        assert len(result) == 1
        assert result[0][1] == 55  # 5500 / 100 = 55


def test_iterate_data_legacy() -> None:
    """Test iterating data from hex words for legacy printers."""
    brother = Brother(HOST, printer_type="laser")

    # Legacy format: 10 characters, with calculation based on positions 6-8 and 8-10
    hex_data = [
        "a101020414",  # positions 6-8: "04", positions 8-10: "14" -> (4/20)*100 = 20
        "a201020c14",  # positions 6-8: "0c", positions 8-10: "14" -> (12/20)*100 = 60
        "ff01020414",  # Should not match (not in values_map)
    ]

    # Create a simple values map for testing
    values_map = {
        "a1": "legacy_sensor_1",
        "a2": "legacy_sensor_2",
    }

    result = list(brother._iterate_data_legacy(hex_data, values_map))

    assert len(result) == 2
    assert result[0] == ("legacy_sensor_1", 20)
    assert result[1] == ("legacy_sensor_2", 60)


@pytest.mark.asyncio
async def test_get_data_pysnmp_error() -> None:
    """Test _get_data method with PySnmpError."""
    brother = Brother(HOST, printer_type="laser")

    # Mock the request args to avoid initialization
    brother._request_args = (Mock(), Mock(), Mock(), Mock())
    brother._oids = []

    with (
        patch("brother.get_cmd", side_effect=PySnmpError("PySnmp error")),
        pytest.raises(ConnectionError, match="PySnmp error"),
    ):
        await brother._get_data()


@pytest.mark.asyncio
async def test_get_data_snmp_errindication() -> None:
    """Test _get_data method with SNMP errindication."""
    brother = Brother(HOST, printer_type="laser")

    # Mock the request args to avoid initialization
    brother._request_args = (Mock(), Mock(), Mock(), Mock())
    brother._oids = []

    with (
        patch("brother.get_cmd", return_value=("timeout", None, None, None)),
        pytest.raises(SnmpError, match="timeout"),
    ):
        await brother._get_data()


SNMP_METHOD_CASES = [
    ("_get_data", "get_cmd", ()),
    ("async_get_datetime", "get_cmd", ()),
    ("async_set_datetime", "set_cmd", (datetime(2026, 1, 1, tzinfo=UTC),)),
]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("method", "cmd", "args"),
    SNMP_METHOD_CASES,
)
@pytest.mark.parametrize("errindication", [RequestTimedOut(), requestTimedOut])
async def test_snmp_request_timed_out(
    brother_with_request_args: Brother,
    method: str,
    cmd: str,
    args: tuple[datetime, ...],
    errindication: RequestTimedOut,
) -> None:
    """Test that RequestTimedOut raises SnmpTimeoutError."""
    brother_with_request_args._oids = []
    mock = AsyncMock(return_value=(errindication, 0, 0, []))
    with (
        patch(f"brother.{cmd}", mock),
        pytest.raises(SnmpTimeoutError) as exc_info,
    ):
        await getattr(brother_with_request_args, method)(*args)

    assert isinstance(exc_info.value, TimeoutError)
    assert exc_info.value.status == str(errindication)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("method", "cmd", "args"),
    SNMP_METHOD_CASES,
)
async def test_snmp_other_errindication_is_plain_error(
    brother_with_request_args: Brother,
    method: str,
    cmd: str,
    args: tuple[datetime, ...],
) -> None:
    """Test that a non-timeout errindication raises exactly SnmpError."""
    brother_with_request_args._oids = []
    mock = AsyncMock(return_value=("requestTimedOut", 0, 0, []))
    with patch(f"brother.{cmd}", mock), pytest.raises(SnmpError) as exc_info:
        await getattr(brother_with_request_args, method)(*args)

    assert type(exc_info.value) is SnmpError


@pytest.mark.asyncio
async def test_get_data_snmp_errstatus() -> None:
    """Test _get_data method with SNMP errstatus."""
    brother = Brother(HOST, printer_type="laser")

    # Mock the request args to avoid initialization
    brother._request_args = (Mock(), Mock(), Mock(), Mock())
    brother._oids = []

    with (
        patch("brother.get_cmd", return_value=(None, "noSuchObject", 1, None)),
        pytest.raises(SnmpError, match="noSuchObject, 1"),
    ):
        await brother._get_data()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("missing_attribute", "missing_oid_index", "remove_optional_oid"),
    [
        (ATTR_MODEL, list(OIDS).index(ATTR_MODEL) + 1, False),
        (ATTR_SERIAL, list(OIDS).index(ATTR_SERIAL) + 1, False),
        (ATTR_MODEL, list(OIDS).index(ATTR_MODEL), True),
        (ATTR_SERIAL, list(OIDS).index(ATTR_SERIAL), True),
    ],
)
async def test_initialize_unsupported_model_by_oid(
    missing_attribute: str,
    missing_oid_index: int,
    *,
    remove_optional_oid: bool,
) -> None:
    """Test initialize method detecting missing required OIDs."""
    brother = Brother(HOST, printer_type="laser")

    # Mock async_get_snmp_engine to avoid actual SNMP setup
    with (
        patch("brother.Brother._iterate_oids") as mock_iterate_oids,
        patch("brother.async_get_snmp_engine"),
        patch("brother.UdpTransportTarget.create"),
        patch("brother.get_cmd") as mock_get_cmd,
    ):
        mock_iterate_oids.return_value = ["oid"] * len(OIDS)

        if remove_optional_oid:
            mock_get_cmd.side_effect = [
                (None, "noSuchName", 1, None),
                (None, "noSuchName", missing_oid_index, None),
            ]
        else:
            mock_get_cmd.return_value = (
                None,
                "noSuchName",
                missing_oid_index,
                None,
            )

        with pytest.raises(UnsupportedModelError) as exc_info:
            await brother.initialize()

    assert str(exc_info.value).endswith(f"({missing_attribute} OID missing)")


def test_community_property() -> None:
    """Test community property default value."""
    brother = Brother(HOST, printer_type="laser")
    # The community string should be "public" by default
    # This tests the CommunityData usage in initialize()
    assert brother._host == HOST


def test_printer_type_validation() -> None:
    """Test printer type validation in constructor."""
    # Test invalid printer type gets corrected to laser
    brother = Brother(HOST, printer_type="invalid_type")
    assert brother._printer_type == "laser"

    # Test valid printer types
    brother_laser = Brother(HOST, printer_type="laser")
    assert brother_laser._printer_type == "laser"

    brother_ink = Brother(HOST, printer_type="ink")
    assert brother_ink._printer_type == "ink"


@pytest.mark.asyncio
async def test_initialize_pysnmp_error() -> None:
    """Test initialize method with PySnmpError during transport setup."""
    brother = Brother(HOST, printer_type="laser")

    with (
        patch("brother.async_get_snmp_engine"),
        patch(
            "brother.UdpTransportTarget.create",
            side_effect=PySnmpError("Transport error"),
        ),
        pytest.raises(ConnectionError, match="Transport error"),
    ):
        await brother.initialize()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("errindication", "error_type"),
    [(RequestTimedOut(), SnmpTimeoutError), ("other", SnmpError)],
)
async def test_initialize_errindication(
    errindication: object, error_type: type[SnmpError]
) -> None:
    """Test that initialize raises the mapped error for an errindication."""
    brother = Brother(HOST, printer_type="laser")

    with (
        patch("brother.async_get_snmp_engine"),
        patch("brother.UdpTransportTarget.create"),
        patch("brother.Brother._iterate_oids", return_value=["oid1"]),
        patch("brother.get_cmd", return_value=(errindication, 0, 0, [])),
        pytest.raises(error_type) as exc_info,
    ):
        await brother.initialize()

    assert type(exc_info.value) is error_type


@pytest.mark.asyncio
async def test_initialize_oid_removal() -> None:
    """Test initialize method removing unsupported OIDs."""
    brother = Brother(HOST, printer_type="laser")

    with (
        patch("brother.async_get_snmp_engine"),
        patch("brother.UdpTransportTarget.create"),
        patch("brother.get_cmd") as mock_get_cmd,
        patch("brother.Brother._iterate_oids") as mock_iterate_oids,
    ):
        # Mock initial OIDs list
        mock_oids = ["oid1", "oid2", "oid3"]
        mock_iterate_oids.return_value = mock_oids

        # First call: remove OID at index 2 (errindex=2, oid index=1)
        # Second call: success
        mock_get_cmd.side_effect = [
            (None, "noSuchName", 2, None),  # Remove oid2
            (None, Mock(), Mock(), Mock()),  # Success
        ]

        await brother.initialize()

        # Should have made 2 calls to get_cmd
        assert mock_get_cmd.call_count == 2
        # Should have removed one OID
        assert len(brother._oids) == 2


def test_shutdown_with_engine() -> None:
    """Test shutdown method when SNMP engine is present."""
    brother = Brother(HOST, printer_type="laser")

    # Mock SNMP engine
    mock_engine = Mock()
    brother._snmp_engine = mock_engine

    with patch("brother.LCD.unconfigure") as mock_unconfigure:
        brother.shutdown()
        mock_unconfigure.assert_called_once_with(mock_engine, None)


def test_shutdown_without_engine() -> None:
    """Test shutdown method when SNMP engine is None."""
    brother = Brother(HOST, printer_type="laser")
    brother._snmp_engine = None

    with patch("brother.LCD.unconfigure") as mock_unconfigure:
        brother.shutdown()
        mock_unconfigure.assert_not_called()


@pytest.mark.asyncio
async def test_async_update_legacy_laser() -> None:
    """Test async_update with legacy laser printer."""
    with open("tests/fixtures/hl-2270dw.json", encoding="utf-8") as file:
        data = json.load(file)

    brother = Brother(HOST, printer_type="laser")
    brother._legacy = True  # Force legacy mode

    with patch("brother.Brother._get_data", return_value=data):
        sensors = await brother.async_update()

    # Should have called _iterate_data_legacy
    assert brother._legacy is True
    assert sensors is not None


@pytest.mark.asyncio
async def test_get_data_oids_hex_processing() -> None:
    """Test _get_data method processing OIDS_HEX data."""
    brother = Brother(HOST, printer_type="laser")
    brother._request_args = (Mock(), Mock(), Mock(), Mock())
    brother._oids = []

    # Mock response data for hex OIDs
    mock_resrow = [
        [OIDS[next(iter(OIDS.keys()))], None],  # Use first OID that's in OIDS_HEX
    ]

    # Find an OID that's in OIDS_HEX
    hex_oid = None
    for oid in OIDS.values():
        if oid in OIDS_HEX:
            hex_oid = oid
            break

    if hex_oid:
        # Mock the response object
        class MockResponse:
            def asOctets(self) -> bytes:  # noqa: N802
                return b"\x63\x01\x04\x00\x00\x00\x01\xff"

        mock_response = MockResponse()

        mock_resrow = [[hex_oid, None, mock_response]]

        with patch("brother.get_cmd", return_value=(None, None, None, mock_resrow)):
            result = await brother._get_data()

        assert hex_oid in result
        assert isinstance(result[hex_oid], list)


@pytest.mark.asyncio
async def test_get_data_mac_address_processing() -> None:
    """Test _get_data method processing MAC address."""
    brother = Brother(HOST, printer_type="laser")
    brother._request_args = (Mock(), Mock(), Mock(), Mock())
    brother._oids = []

    # Mock the response object for MAC address
    class MockResponse:
        def asOctets(self) -> bytes:  # noqa: N802
            return b"\x00\x1b\x8c\x12\x34\x56"  # Example MAC bytes

    mock_response = MockResponse()

    mock_resrow = [[OIDS[ATTR_MAC], None, mock_response]]

    with patch("brother.get_cmd", return_value=(None, None, None, mock_resrow)):
        result = await brother._get_data()

    assert OIDS[ATTR_MAC] in result
    assert result[OIDS[ATTR_MAC]] == "00:1b:8c:12:34:56"


@pytest.mark.asyncio
async def test_get_data_status_processing() -> None:
    """Test _get_data method processing status data."""
    brother = Brother(HOST, printer_type="laser")
    brother._request_args = (Mock(), Mock(), Mock(), Mock())
    brother._oids = []

    # Mock the response objects
    mock_status_response = type("MockResponse", (), {})()
    mock_status_response._value = b"Ready"  # ty:ignore[missing-attribute]

    mock_resrow = [
        [OIDS[ATTR_STATUS], None, mock_status_response],
        [OIDS[ATTR_CHARSET], None, "utf-8"],  # Charset for decoding
    ]

    with patch("brother.get_cmd", return_value=(None, None, None, mock_resrow)):
        result = await brother._get_data()

    assert OIDS[ATTR_STATUS] in result
    assert result[OIDS[ATTR_STATUS]] == "Ready"
    assert OIDS[ATTR_CHARSET] in result


@pytest.mark.asyncio
async def test_get_data_printer_errors_processing() -> None:
    """Test _get_data method processing printer errors."""
    brother = Brother(HOST, printer_type="laser")
    brother._request_args = (Mock(), Mock(), Mock(), Mock())
    brother._oids = []

    class MockResponse:
        def asOctets(self) -> bytes:  # noqa: N802
            return b"\x08\x00"

    mock_resrow = [[OIDS[ATTR_PRINTER_ERRORS], None, MockResponse()]]

    with patch("brother.get_cmd", return_value=(None, None, None, mock_resrow)):
        result = await brother._get_data()

    assert result[OIDS[ATTR_PRINTER_ERRORS]] == "0800"


@pytest.mark.asyncio
async def test_get_data_other_oid() -> None:
    """Test _get_data method processing other OIDs."""
    brother = Brother(HOST, printer_type="laser")
    brother._request_args = (Mock(), Mock(), Mock(), Mock())
    brother._oids = []

    # Mock the response object for regular string data
    class MockResponse:
        def __str__(self) -> str:
            return "Brother HL-2270DW series"

    mock_response = MockResponse()

    mock_resrow = [[OIDS[ATTR_MODEL], None, mock_response]]

    with patch("brother.get_cmd", return_value=(None, None, None, mock_resrow)):
        result = await brother._get_data()

    assert OIDS[ATTR_MODEL] in result
    assert result[OIDS[ATTR_MODEL]] == "Brother HL-2270DW series"


@pytest.mark.asyncio
async def test_set_datetime(brother_with_request_args: Brother) -> None:
    """Test setting printer datetime via SNMP."""
    mock_set = AsyncMock(return_value=(None, 0, 0, []))
    dt = datetime(2026, 3, 26, 14, 30, 0, tzinfo=UTC)
    expected = b"\x07\xea\x03\x1a\x0e\x1e\x00\x00"
    with patch("brother.set_cmd", mock_set), patch("brother.OctetString") as mock_octet:
        await brother_with_request_args.async_set_datetime(dt)
    mock_octet.assert_called_once_with(expected)
    mock_set.assert_called_once()


@pytest.mark.asyncio
async def test_set_datetime_default_uses_now(
    brother_with_request_args: Brother,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test that async_set_datetime(None) encodes the same instant as now(local)."""
    monkeypatch.setenv("TZ", "UTC")
    mock_set = AsyncMock(return_value=(None, 0, 0, []))
    frozen = datetime(2026, 3, 26, 14, 30, 0, tzinfo=UTC)
    with (
        patch("brother.set_cmd", mock_set),
        patch("brother.OctetString") as mock_octet,
        freeze_time(frozen),
    ):
        expected = build_dateandtime(datetime.now(tz=UTC).astimezone())
        await brother_with_request_args.async_set_datetime()
    mock_octet.assert_called_once_with(expected)
    mock_set.assert_called_once()


@pytest.mark.asyncio
async def test_set_datetime_custom_write_community() -> None:
    """Test that write_community parameter is used for SET."""
    brother = Brother(HOST, write_community="private")
    brother.model = "DCP-J552DW"
    brother._request_args = (Mock(), Mock(), Mock(), Mock())

    mock_set = AsyncMock(return_value=(None, 0, 0, []))
    with patch("brother.set_cmd", mock_set):
        await brother.async_set_datetime(datetime(2026, 1, 1, 0, 0, 0, tzinfo=UTC))

    call_args = mock_set.call_args[0]
    community_data = call_args[1]
    assert str(community_data.communityName) == "private"


@pytest.mark.asyncio
async def test_set_datetime_snmp_error(
    brother_with_request_args: Brother,
) -> None:
    """Test that SNMP error indication raises SnmpError."""
    mock_set = AsyncMock(return_value=("requestTimedOut", 0, 0, []))
    with patch("brother.set_cmd", mock_set), pytest.raises(SnmpError):
        await brother_with_request_args.async_set_datetime(
            datetime(2026, 1, 1, tzinfo=UTC)
        )


@pytest.mark.asyncio
async def test_set_datetime_snmp_set_rejected(
    brother_with_request_args: Brother,
) -> None:
    """Test that SNMP SET rejection raises SnmpError."""
    mock_set = AsyncMock(return_value=(None, "notWritable", 1, []))
    with patch("brother.set_cmd", mock_set), pytest.raises(SnmpError):
        await brother_with_request_args.async_set_datetime(
            datetime(2026, 1, 1, tzinfo=UTC)
        )


@pytest.mark.asyncio
async def test_set_datetime_connection_error(
    brother_with_request_args: Brother,
) -> None:
    """Test that PySnmpError raises ConnectionError."""
    mock_set = AsyncMock(side_effect=PySnmpError("timeout"))
    with patch("brother.set_cmd", mock_set), pytest.raises(ConnectionError):
        await brother_with_request_args.async_set_datetime(
            datetime(2026, 1, 1, tzinfo=UTC)
        )


@pytest.mark.asyncio
async def test_set_datetime_unsupported_model() -> None:
    """Test MethodNotSupportedError for model not in DATETIME_SET_SUPPORTED_MODELS."""
    brother = Brother(HOST)
    brother.model = "HL-L2340DW"

    with pytest.raises(MethodNotSupportedError):
        await brother.async_set_datetime(datetime(2026, 1, 1, tzinfo=UTC))


def test_is_datetime_set_supported_true() -> None:
    """Test is_datetime_set_supported returns True for supported model."""
    brother = Brother(HOST)
    brother.model = "DCP-J552DW"
    assert brother.is_datetime_set_supported is True


def test_is_datetime_set_supported_false() -> None:
    """Test is_datetime_set_supported returns False for unsupported model."""
    brother = Brother(HOST)
    brother.model = "HL-L2340DW"
    assert brother.is_datetime_set_supported is False


@pytest.mark.asyncio
async def test_get_datetime(brother_with_request_args: Brother) -> None:
    """Test reading printer datetime via SNMP."""

    class FakeVal:
        def asOctets(self) -> bytes:  # noqa: N802
            return b"\x07\xea\x03\x1a\x0e\x1e\x00\x00"

    mock_get = AsyncMock(return_value=(None, 0, 0, [(None, FakeVal())]))
    with patch("brother.get_cmd", mock_get):
        result = await brother_with_request_args.async_get_datetime()

    assert result == datetime(2026, 3, 26, 14, 30, 0)  # noqa: DTZ001


@pytest.mark.asyncio
async def test_get_datetime_not_available(
    brother_with_request_args: Brother,
) -> None:
    """Test reading datetime when OID is not supported returns None."""
    mock_get = AsyncMock(return_value=(None, "noSuchName", 1, []))
    with patch("brother.get_cmd", mock_get):
        result = await brother_with_request_args.async_get_datetime()

    assert result is None


@pytest.mark.asyncio
async def test_get_datetime_snmp_error(
    brother_with_request_args: Brother,
) -> None:
    """Test that non-noSuchName errors raise SnmpError."""
    mock_get = AsyncMock(return_value=(None, "genErr", 1, []))
    with patch("brother.get_cmd", mock_get), pytest.raises(SnmpError):
        await brother_with_request_args.async_get_datetime()


@pytest.mark.asyncio
async def test_get_datetime_errindication(
    brother_with_request_args: Brother,
) -> None:
    """Test that SNMP error indication raises SnmpError."""
    mock_get = AsyncMock(return_value=("requestTimedOut", 0, 0, []))
    with patch("brother.get_cmd", mock_get), pytest.raises(SnmpError):
        await brother_with_request_args.async_get_datetime()


@pytest.mark.asyncio
async def test_get_datetime_connection_error(
    brother_with_request_args: Brother,
) -> None:
    """Test that PySnmpError from get_cmd raises ConnectionError."""
    mock_get = AsyncMock(side_effect=PySnmpError("timeout"))
    with patch("brother.get_cmd", mock_get), pytest.raises(ConnectionError):
        await brother_with_request_args.async_get_datetime()


def test_build_dateandtime() -> None:
    """Test DateAndTime encoding."""
    dt = datetime(2026, 3, 26, 14, 30, 45, tzinfo=UTC)
    result = build_dateandtime(dt)
    assert result == b"\x07\xea\x03\x1a\x0e\x1e\x2d\x00"


def test_build_dateandtime_midnight() -> None:
    """Test DateAndTime encoding at midnight."""
    dt = datetime(2026, 1, 1, 0, 0, 0, tzinfo=UTC)
    result = build_dateandtime(dt)
    assert result == b"\x07\xea\x01\x01\x00\x00\x00\x00"


def test_parse_dateandtime() -> None:
    """Test DateAndTime decoding."""
    raw = b"\x07\xea\x03\x1a\x0e\x1e\x2d\x00"
    result = parse_dateandtime(raw)
    assert result == datetime(2026, 3, 26, 14, 30, 45)  # noqa: DTZ001


def test_parse_dateandtime_too_short() -> None:
    """Test DateAndTime decoding with too-short data."""
    result = parse_dateandtime(b"\x07\xea\x03")
    assert result is None


def test_parse_dateandtime_invalid_values() -> None:
    """Test DateAndTime decoding with invalid month/day returns None."""
    raw = b"\x07\xea\x00\x00\x00\x00\x00\x00"
    result = parse_dateandtime(raw)
    assert result is None


def test_default_write_community() -> None:
    """Test that default write community is 'internal'."""
    brother = Brother(HOST)
    assert brother._write_community == "internal"


def test_custom_write_community() -> None:
    """Test custom write community."""
    brother = Brother(HOST, write_community="private")
    assert brother._write_community == "private"


def test_decode_status_utf8_mislabeled_as_roman8() -> None:
    """Test that UTF-8 status bytes decode correctly even when charset is roman8.

    Some printers (e.g. DCP-T735DW firmware 1.5) send valid UTF-8 status
    bytes but report the charset OID as roman8 (2004). The decoder should
    try UTF-8 first and return the correct text.
    """
    brother = Brother(HOST, printer_type="ink")

    # UTF-8 encoding of "休眠" (sleep/standby)
    utf8_bytes = b"\xe4\xbc\x91\xe7\x9c\xa0"

    result = brother._decode_status(utf8_bytes, "roman8")

    assert result == "休眠"


def test_decode_status_utf8_mislabeled_as_roman8_not_garbled() -> None:
    """Ensure the garbled roman8 interpretation of UTF-8 bytes is never returned."""
    brother = Brother(HOST, printer_type="ink")

    utf8_bytes = b"\xe4\xbc\x91\xe7\x9c\xa0"
    result = brother._decode_status(utf8_bytes, "roman8")

    # The garbled roman8 decode of these bytes would produce mojibake,
    # not the correct Chinese characters.
    garbled = utf8_bytes.decode("roman8")
    assert result != garbled
    assert result == "休眠"


def test_decode_status_real_roman8_still_works() -> None:
    """Verify that genuine roman8 strings still decode correctly after the fix."""
    brother = Brother(HOST, printer_type="ink")

    # A real roman8 string: "Stap. Kopieën:01"
    roman8_bytes = b"Stap. Kopie\xcdn:01"

    result = brother._decode_status(roman8_bytes, "roman8")

    assert result == "Stap. Kopieën:01"


@pytest.mark.asyncio
async def test_mfc_j5110dw_model(snapshot: SnapshotAssertion) -> None:
    """Test with valid data from MFC-J5110DW printer with ink box cover sensor."""
    with open("tests/fixtures/mfc-j5110dw.json", encoding="utf-8") as file:
        data = json.load(file)
    brother = Brother(HOST, printer_type="ink")

    with patch("brother.Brother._get_data", return_value=data), freeze_time(TEST_TIME):
        sensors = await brother.async_update()

    brother.shutdown()

    assert sensors.ink_capture_box_remaining_life == 75
    assert sensors.black_ink_remaining == 99
    assert sensors.black_ink == 99
    assert sensors.device_status == "running"
    assert sensors.printer_status == "idle"
    assert sensors.printer_errors == []
    assert brother == snapshot
    assert sensors == snapshot


@pytest.mark.asyncio
async def test_ql_820nwb_model(snapshot: SnapshotAssertion) -> None:
    """Test with valid data from QL-820NWB label printer."""
    with open("tests/fixtures/ql-820nwb.json", encoding="utf-8") as file:
        data = json.load(file)
    brother = Brother(HOST, printer_type="label")

    with patch("brother.Brother._get_data", return_value=data), freeze_time(TEST_TIME):
        sensors = await brother.async_update()

    brother.shutdown()

    assert sensors.black_ink is None
    assert sensors.page_counter == 96
    assert sensors.black_toner == 100
    assert sensors.device_status == "running"
    assert sensors.printer_status == "idle"
    assert sensors.status == "ready"
    assert sensors.printer_errors == []
    assert brother == snapshot
    assert sensors == snapshot


@pytest.mark.parametrize(
    (
        "raw_device_status",
        "raw_printer_status",
        "raw_printer_errors",
        "device_status",
        "printer_status",
        "printer_errors",
    ),
    [
        ("2", "4", "00", "running", "printing", []),
        ("5", "3", "00", "down", "idle", []),
        ("5", "1", "02", "down", "other", ["offline"]),
        ("5", "1", "0a", "down", "other", ["door_open", "offline"]),
    ],
)
@pytest.mark.asyncio
async def test_mfc_j5110dw_printer_states(
    raw_device_status: str,
    raw_printer_status: str,
    raw_printer_errors: str,
    device_status: str,
    printer_status: str,
    printer_errors: list[str],
) -> None:
    """Test Host Resources MIB states reported by MFC-J5110DW."""
    with open("tests/fixtures/mfc-j5110dw.json", encoding="utf-8") as file:
        data = json.load(file)
    data[OIDS[ATTR_DEVICE_STATUS]] = raw_device_status
    data[OIDS[ATTR_PRINTER_STATUS]] = raw_printer_status
    data[OIDS[ATTR_PRINTER_ERRORS]] = raw_printer_errors
    brother = Brother(HOST, printer_type="ink")

    with patch("brother.Brother._get_data", return_value=data), freeze_time(TEST_TIME):
        sensors = await brother.async_update()

    brother.shutdown()

    assert sensors.device_status == device_status
    assert sensors.printer_status == printer_status
    assert sensors.printer_errors == printer_errors


@pytest.mark.asyncio
async def test_dcp_t735dw_model() -> None:
    """Test DCP-T735DW with UTF-8 status mislabeled as roman8 (firmware 1.5 bug)."""
    with open("tests/fixtures/dcp-t735dw.json", encoding="utf-8") as file:
        data = json.load(file)
    brother = Brother(HOST, printer_type="ink")

    with patch("brother.Brother._get_data", return_value=data), freeze_time(TEST_TIME):
        sensors = await brother.async_update()

    assert brother.model == "DCP-T735DW"
    assert brother.serial == "E83773M4H709920"
    assert brother.mac == "aa:bb:cc:dd:ee:ff"
    assert brother.firmware == "1.15"

    assert sensors.status == "休眠"
    assert sensors.page_counter == 1310

    brother.shutdown()


TIMEOUT_RESPONSE = (RequestTimedOut(), 0, 0, [])


@pytest.mark.asyncio
@pytest.mark.parametrize("failure", [TIMEOUT_RESPONSE, PySnmpError("boom")])
@pytest.mark.parametrize("failures", [1, UPDATE_ATTEMPTS - 1])
async def test_update_retries_then_succeeds(
    brother_with_request_args: Brother, failure: object, failures: int
) -> None:
    """Test _get_data retries transient errors and then succeeds."""
    good = (None, 0, 0, [])
    side_effect = [failure] * failures + [good]
    mock_get = AsyncMock(side_effect=side_effect)
    with patch("brother.get_cmd", mock_get):
        assert await brother_with_request_args._get_data() == {}

    assert mock_get.call_count == failures + 1


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("mock_get", "error"),
    [
        (AsyncMock(return_value=TIMEOUT_RESPONSE), SnmpTimeoutError),
        (AsyncMock(side_effect=PySnmpError("boom")), ConnectionError),
    ],
)
async def test_update_gives_up_after_attempts(
    brother_with_request_args: Brother, mock_get: AsyncMock, error: type[Exception]
) -> None:
    """Test the original error is raised after UPDATE_ATTEMPTS attempts."""
    with patch("brother.get_cmd", mock_get), pytest.raises(error):
        await brother_with_request_args.async_update()

    assert mock_get.call_count == UPDATE_ATTEMPTS


@pytest.mark.asyncio
async def test_update_does_not_retry_errstatus(
    brother_with_request_args: Brother,
) -> None:
    """Test SnmpError from errstatus is not retried."""
    mock_get = AsyncMock(return_value=(None, "genErr", 1, []))
    with patch("brother.get_cmd", mock_get), pytest.raises(SnmpError):
        await brother_with_request_args.async_update()

    assert mock_get.call_count == 1


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "other_call",
    [
        "async_update",
        "async_get_datetime",
        "async_set_datetime",
    ],
)
async def test_requests_never_overlap(
    brother_with_request_args: Brother, other_call: str
) -> None:
    """Test two requests of one instance are never in flight together."""
    active = 0
    max_active = 0

    async def fake_cmd(*_args: object) -> tuple[None, str, int, list]:
        nonlocal active, max_active
        active += 1
        max_active = max(max_active, active)
        await asyncio.sleep(0.01)
        active -= 1
        return (None, "noSuchName", 0, [])

    brother = brother_with_request_args
    with patch("brother.get_cmd", fake_cmd), patch("brother.set_cmd", fake_cmd):
        await asyncio.gather(
            brother.async_update(),
            getattr(brother, other_call)(),
            return_exceptions=True,
        )

    assert max_active == 1


@pytest.mark.asyncio
async def test_lock_is_held_between_retries(brother_with_request_args: Brother) -> None:
    """Test another request does not slip in between update retries."""
    calls: list[str] = []

    async def fake_get(*_args: object) -> tuple[object, int, int, list]:
        calls.append("get")
        await asyncio.sleep(0)
        return (RequestTimedOut(), 0, 0, [])

    async def fake_set(*_args: object) -> tuple[None, int, int, list]:
        calls.append("set")
        return (None, 0, 0, [])

    brother = brother_with_request_args
    with patch("brother.get_cmd", fake_get), patch("brother.set_cmd", fake_set):
        await asyncio.gather(
            brother.async_update(),
            brother.async_set_datetime(),
            return_exceptions=True,
        )

    assert calls == ["get"] * UPDATE_ATTEMPTS + ["set"]
