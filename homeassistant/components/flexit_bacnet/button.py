"""The Flexit Nordic (BACnet) integration."""

import asyncio.exceptions
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import override

from flexit_bacnet import FlexitBACnet
from flexit_bacnet.bacnet import DecodingError

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DOMAIN
from .coordinator import FlexitConfigEntry, FlexitCoordinator
from .entity import FlexitEntity


@dataclass(kw_only=True, frozen=True)
class FlexitButtonEntityDescription(ButtonEntityDescription):
    """Describes a Flexit button entity."""

    press_fn: Callable[[FlexitBACnet], Awaitable[None]]


BUTTONS: tuple[FlexitButtonEntityDescription, ...] = (
    FlexitButtonEntityDescription(
        key="change_filter",
        translation_key="change_filter",
        entity_category=EntityCategory.CONFIG,
        # Resets the air filter operating time and acknowledges the
        # "1020 - Time to replace air filter" alarm
        press_fn=lambda data: data.reset_filter(),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: FlexitConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up Flexit (bacnet) button from a config entry."""
    coordinator = config_entry.runtime_data

    async_add_entities(
        FlexitButton(coordinator, description) for description in BUTTONS
    )


PARALLEL_UPDATES = 1


class FlexitButton(FlexitEntity, ButtonEntity):
    """Representation of a Flexit button."""

    entity_description: FlexitButtonEntityDescription

    def __init__(
        self,
        coordinator: FlexitCoordinator,
        entity_description: FlexitButtonEntityDescription,
    ) -> None:
        """Initialize Flexit (bacnet) button."""
        super().__init__(coordinator)

        self.entity_description = entity_description
        self._attr_unique_id = (
            f"{coordinator.device.serial_number}-{entity_description.key}"
        )

    @override
    async def async_press(self) -> None:
        """Press the button."""
        try:
            await self.entity_description.press_fn(self.coordinator.data)
        except (asyncio.exceptions.TimeoutError, ConnectionError, DecodingError) as exc:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key=self.entity_description.key,
            ) from exc
        finally:
            await self.coordinator.async_refresh()
