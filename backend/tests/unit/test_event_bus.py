import pytest
from app.workers.events import EventEnvelope, EventBus

def test_event_envelope_has_version_session_and_server_timestamp():
    event = EventEnvelope(type="fusion_snapshot", session_id="s-1", payload={})
    assert event.version == 1
    assert event.session_id == "s-1"
    assert event.server_timestamp > 0

@pytest.mark.anyio
async def test_event_bus_publishing_and_queue():
    bus = EventBus()
    queue = await bus.subscribe("s-1")
    event = EventEnvelope.create("test_event", "s-1", {"msg": "hello"})
    await bus.publish(event)
    received = await queue.get()
    assert received.type == "test_event"
    assert received.payload["msg"] == "hello"
    bus.unsubscribe("s-1", queue)
