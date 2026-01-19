# app/tools/proteus_wrapper.py
import asyncio
from proteus import config, Model
from typing import List, Dict, Any
from app.core.config import settings

class AsyncProteusWrapper:
    """
    Async wrapper for Proteus (synchronous).
    Prevents blocking FastAPI event loop.
    """

    def __init__(self):
        self.config = None

    async def _setup_config(self):
        if self.config is None:
            def sync_setup():
                return True
            self.config = await asyncio.to_thread(sync_setup)

    async def get_model(self, model_name: str):
        await self._setup_config()
        def sync_get():
            return Model.get(model_name)
        return await asyncio.to_thread(sync_get)

    async def search(self, model_name: str, domain: List, limit: int = 100) -> List[Any]:
        model = await self.get_model(model_name)
        def sync_search():
            return model.search(domain, limit=limit)
        return await asyncio.to_thread(sync_search)

    async def create(self, model_name: str, values: List[Dict]) -> List[int]:
        model = await self.get_model(model_name)
        def sync_create():
            return model.create(values)
        return await asyncio.to_thread(sync_create)

    async def read(self, model_name: str, ids: List[int], fields: List[str]) -> List[Dict]:
        model = await self.get_model(model_name)
        def sync_read():
            records = model.browse(ids)
            return [r.read(fields)[0] for r in records]
        return await asyncio.to_thread(sync_read)

    async def write(self, model_name: str, ids: List[int], values: Dict) -> bool:
        model = await self.get_model(model_name)
        def sync_write():
            records = model.browse(ids)
            records.write(values)
            return True
        return await asyncio.to_thread(sync_write)