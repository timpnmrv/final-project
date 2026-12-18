import asyncio
import random
from time import monotonic

import httpx


class Calendar:
    def __init__(self, client):
        self.client = client
        self.cache = {}
        self.locks = {}
        self.retry_after = {}

    async def workday(self, day):
        # Если пришло два запроса на одну дату, второй дождётся результата первого.
        lock = self.locks.setdefault(day, asyncio.Lock())
        async with lock:
            if day in self.cache:
                return self.cache[day], False
            if monotonic() < self.retry_after.get(day, 0):
                return day.weekday() < 5, True

            for attempt in range(3):
                try:
                    response = await self.client.get(day.strftime("%Y%m%d"))
                    if response.status_code == 200 and response.text.strip() in ("0", "1"):
                        working = response.text.strip() == "0"
                        self.cache[day] = working
                        return working, False
                    if response.status_code < 500:
                        break
                except (httpx.TimeoutException, httpx.NetworkError, httpx.RemoteProtocolError):
                    pass
                except httpx.RequestError:
                    break
                if attempt < 2:
                    await asyncio.sleep(0.2 * 2**attempt + random.uniform(0, 0.1))

            self.retry_after[day] = monotonic() + 10
            return day.weekday() < 5, True
