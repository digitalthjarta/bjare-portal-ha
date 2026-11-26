"""Tests for Bjäre Fiber Säsong against a mocked portal."""

import json
from datetime import date, timedelta

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.bjare_fiber.api import ACCESS_URL, PREPAID_URL
from custom_components.bjare_fiber.const import DOMAIN

TODAY = date(2026, 11, 26)


def access(active=True, end="2026-11-29", days=180):
    return {
        "accessId": "12345",
        "streetName": "Testvägen",
        "streetNumber": "1",
        "streetLittera": "",
        "postalCode": "269 91",
        "city": "BÅSTAD",
        "verified": True,
        "prepaid": True,
        "prepaidActive": active,
        "prepaidDeactivateDate": end,
        "prepaidDaysLeft": days,
    }


async def setup(hass, aioclient_mock, data):
    aioclient_mock.get(ACCESS_URL, json=data)
    entry = MockConfigEntry(domain=DOMAIN, unique_id="12345", data={"access_id": "12345"})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def posted(aioclient_mock):
    method, url, data, _ = aioclient_mock.mock_calls[-1]
    assert method == "POST" and str(url) == PREPAID_URL
    return json.loads(data)


async def test_config_flow(hass: HomeAssistant, aioclient_mock):
    aioclient_mock.get(ACCESS_URL, json=access())
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert result["type"] is FlowResultType.FORM and result["step_id"] == "confirm"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Testvägen 1, 269 91 BÅSTAD"


async def test_config_flow_wrong_network(hass: HomeAssistant, aioclient_mock):
    aioclient_mock.get(ACCESS_URL, status=404)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert result["errors"] == {"base": "not_identified"}


async def test_entities_and_turn_off(hass: HomeAssistant, aioclient_mock, freezer):
    freezer.move_to("2026-11-26 12:00:00+01:00")
    await setup(hass, aioclient_mock, access())
    states = {s.entity_id: s.state for s in hass.states.async_all()}
    assert states["switch.bjare_fiber_high_speed"] == "on"
    assert states["sensor.bjare_fiber_days_left"] == "180"
    assert states["sensor.bjare_fiber_deactivates"] == "2026-11-29"
    assert states["date.bjare_fiber_high_speed_until"] == "2026-11-29"

    aioclient_mock.post(PREPAID_URL, json=access(active=False))
    await hass.services.async_call("switch", "turn_off", {"entity_id": "switch.bjare_fiber_high_speed"}, blocking=True)
    assert posted(aioclient_mock)["action"] == "deactivate"
    assert hass.states.get("switch.bjare_fiber_high_speed").state == "off"


async def test_turn_on_uses_default_days(hass: HomeAssistant, aioclient_mock, freezer):
    freezer.move_to("2026-11-26 12:00:00+01:00")
    await setup(hass, aioclient_mock, access(active=False))
    aioclient_mock.post(PREPAID_URL, json=access(end="2026-12-26"))
    await hass.services.async_call("switch", "turn_on", {"entity_id": "switch.bjare_fiber_high_speed"}, blocking=True)
    today = dt_util.now().date()
    assert posted(aioclient_mock) == {"action": "activate", "endDate": (today + timedelta(days=30)).isoformat()}
    assert hass.states.get("switch.bjare_fiber_high_speed").state == "on"


async def test_turn_on_capped_and_pending_date(hass: HomeAssistant, aioclient_mock, freezer):
    freezer.move_to("2026-11-26 12:00:00+01:00")
    await setup(hass, aioclient_mock, access(active=False, days=5))
    today = dt_util.now().date()
    # Pending date chosen while off is used on next activation.
    await hass.services.async_call(
        "date", "set_value",
        {"entity_id": "date.bjare_fiber_high_speed_until", "date": (today + timedelta(days=2)).isoformat()},
        blocking=True,
    )
    assert hass.states.get("date.bjare_fiber_high_speed_until").state == (today + timedelta(days=2)).isoformat()
    aioclient_mock.post(PREPAID_URL, json=access())
    await hass.services.async_call("switch", "turn_on", {"entity_id": "switch.bjare_fiber_high_speed"}, blocking=True)
    assert posted(aioclient_mock)["endDate"] == (today + timedelta(days=2)).isoformat()


async def test_set_date_while_active_posts_update(hass: HomeAssistant, aioclient_mock, freezer):
    freezer.move_to("2026-11-26 12:00:00+01:00")
    await setup(hass, aioclient_mock, access())
    aioclient_mock.post(PREPAID_URL, json=access(end="2026-12-10"))
    await hass.services.async_call(
        "date", "set_value", {"entity_id": "date.bjare_fiber_high_speed_until", "date": "2026-12-10"}, blocking=True
    )
    assert posted(aioclient_mock) == {"action": "update", "endDate": "2026-12-10"}
    assert hass.states.get("sensor.bjare_fiber_deactivates").state == "2026-12-10"


async def test_options_flow(hass: HomeAssistant, aioclient_mock):
    entry = await setup(hass, aioclient_mock, access())
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(result["flow_id"], {"default_days": 60})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options == {"default_days": 60}
