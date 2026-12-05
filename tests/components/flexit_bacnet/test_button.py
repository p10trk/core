"""Tests for the Flexit Nordic (BACnet) button entities."""

from unittest.mock import AsyncMock

from flexit_bacnet import DecodingError
import pytest
from pytest_homeassistant.common import MockConfigEntry, snapshot_platform
from syrupy.assertion import SnapshotAssertion

from homeassistant.components.button import DOMAIN as BUTTON_DOMAIN, ButtonService
from homeassistant.const import Platform, TargetKey
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er

from . import setup_with_selected_platforms

ENTITY_ID = "button.device_name_change_filter"


@pytest.mark.usefixtures("entity_registry_enabled_by_default")
async def test_buttons(
    hass: HomeAssistant,
    snapshot: SnapshotAssertion,
    entity_registry: er.EntityRegistry,
    mock_flexit_bacnet: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test button entities are created."""

    await setup_with_selected_platforms(hass, mock_config_entry, [Platform.BUTTON])

    await snapshot_platform(hass, entity_registry, snapshot, mock_config_entry.entry_id)


async def test_change_filter(
    hass: HomeAssistant,
    mock_flexit_bacnet: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test that pressing the button resets the air filter operating time."""

    await setup_with_selected_platforms(hass, mock_config_entry, [Platform.BUTTON])
    updates = len(mock_flexit_bacnet.update.mock_calls)

    await hass.services.async_call(
        BUTTON_DOMAIN,
        ButtonService.PRESS,
        {TargetKey.ENTITY_ID: ENTITY_ID},
        blocking=True,
    )

    assert len(mock_flexit_bacnet.reset_filter.mock_calls) == 1
    # the coordinator refreshes after the press
    assert len(mock_flexit_bacnet.update.mock_calls) == updates + 1


async def test_change_filter_error(
    hass: HomeAssistant,
    mock_flexit_bacnet: AsyncMock,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Test that a failed reset raises an error."""

    await setup_with_selected_platforms(hass, mock_config_entry, [Platform.BUTTON])
    mock_flexit_bacnet.reset_filter.side_effect = DecodingError

    with pytest.raises(HomeAssistantError, match="Failed to reset the air filter operating time"):
        await hass.services.async_call(
            BUTTON_DOMAIN,
            ButtonService.PRESS,
            {TargetKey.ENTITY_ID: ENTITY_ID},
            blocking=True,
        )

    assert len(mock_flexit_bacnet.reset_filter.mock_calls) == 1
