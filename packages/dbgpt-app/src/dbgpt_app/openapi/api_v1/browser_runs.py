"""Process-local runs: disconnect detaches delivery, explicit stop cancels work."""

import asyncio
import logging
import uuid
from typing import Dict, Optional, Tuple

active: Dict[str, Tuple[str, Optional[str]]] = {}
tasks: Dict[str, asyncio.Task] = {}
detachments = {}
logger = logging.getLogger(__name__)


def start(conv, owner, stream_factory, cleanup):
    """Reserve synchronously before returning HTTP headers; drain even offline.

    The bounded delivery queue is discarded on detach. History checkpoints are
    still produced by the inner iterator, without accumulating an offline log.
    """
    if conv in active:
        raise ValueError("conversation_run_active")
    token = register(conv, owner)
    queue = asyncio.Queue(maxsize=256)
    attached = True
    entered = False
    finished = False
    wake = asyncio.Event()

    async def produce():
        nonlocal entered, finished
        entered = True
        stream = None
        try:
            stream = stream_factory()
            async for event in stream:
                if attached:
                    await queue.put(event)
                    wake.set()
        except asyncio.CancelledError:
            raise
        except Exception as error:
            logger.exception("Detached Agent stream failed conv=%s", conv)
            if attached:
                await queue.put(error)
                wake.set()
        finally:
            try:
                if stream is not None:
                    await stream.aclose()
            finally:
                try:
                    cleanup()
                finally:
                    release(conv, token)
                    tasks.pop(conv, None)
                    detachments.pop(conv, None)
                    finished = True
                    wake.set()

    task = asyncio.create_task(produce())
    tasks[conv] = task
    # Retrieve cancellation/errors even if no HTTP consumer remains.
    def completed(done):
        nonlocal finished
        if not entered:
            try:
                cleanup()
            finally:
                release(conv, token)
                tasks.pop(conv, None)
                detachments.pop(conv, None)
                finished = True
                wake.set()
        if not done.cancelled():
            done.exception()
    task.add_done_callback(completed)

    class Delivery:
        def __aiter__(self):
            return self

        async def __anext__(self):
            while queue.empty():
                if finished or not attached:
                    raise StopAsyncIteration
                wake.clear()
                await wake.wait()
            event = queue.get_nowait()
            if isinstance(event, Exception):
                raise event
            return event

        async def aclose(self):
            nonlocal attached
            attached = False
            while not queue.empty():
                queue.get_nowait()
            wake.set()

    delivery = Delivery()
    detachments[conv] = delivery.aclose
    return delivery


async def stop(conv):
    task = tasks.get(conv)
    if task is None:
        return True
    # Free delivery backpressure before cancellation/cleanup. The caller will
    # close its HTTP stream after receiving this explicit stop acknowledgement.
    detach = detachments.get(conv)
    if detach is not None:
        await detach()
    if not task.cancelling():
        task.cancel()
    try:
        await asyncio.wait_for(asyncio.shield(task), timeout=5)
    except asyncio.CancelledError:
        if not task.done():
            raise
    except asyncio.TimeoutError:
        return False
    return True

def register(conv: str, owner: Optional[str]) -> str:
    token = uuid.uuid4().hex
    active[conv] = (token, owner)
    return token

def release(conv: str, token: str) -> None:
    if active.get(conv, (None,))[0] == token:
        active.pop(conv, None)
