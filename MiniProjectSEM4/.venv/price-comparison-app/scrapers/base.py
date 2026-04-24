from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class ProductResult:
    name: str
    price: float
    url: str
    platform: str
    image_url: str | None = None

    def to_dict(self):
        return {
            "name": self.name,
            "price": self.price,
            "url": self.url,
            "platform": self.platform,
            "image_url": self.image_url or "",
        }


class BaseScraper(ABC):
    @abstractmethod
    async def search(self, query: str) -> list[ProductResult]:
        pass
