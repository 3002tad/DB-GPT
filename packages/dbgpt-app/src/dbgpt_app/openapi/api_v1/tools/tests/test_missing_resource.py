import asyncio
from dbgpt_app.openapi.api_v1.tools.missing_resource import request_missing_resource


def test_shared_missing_resource_prompts_once_without_serializing_other_tools():
    async def scenario():
        calls = []
        async def ask(resource):
            calls.append(resource)
            await asyncio.sleep(0)
        state = {'_request_missing_resource': ask}
        await asyncio.gather(*(request_missing_resource(state, 'database') for _ in range(3)))
        await request_missing_resource(state, 'knowledge')
        assert calls == ['database', 'knowledge']
        # No callback in a noninteractive tool unit does not block/fabricate bindings.
        await request_missing_resource({}, 'database')
    asyncio.run(scenario())
