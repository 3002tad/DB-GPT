"""Request a missing execution prerequisite once, without limiting other tools."""
import asyncio


async def request_missing_resource(state, resource):
    handler = state.get('_request_missing_resource')
    if handler is None:
        return
    lock = state.setdefault('_missing_resource_lock', asyncio.Lock())
    async with lock:
        asked = state.setdefault('_missing_resources_asked', set())
        if resource in asked:
            return
        asked.add(resource)
        await handler(resource)
