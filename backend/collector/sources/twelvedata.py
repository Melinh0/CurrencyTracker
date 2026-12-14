
import json
import httpx
from typing import List, Dict, Any, Optional
from decimal import Decimal
from datetime import datetime

from .base import BaseSource, ExchangeRate, CollectionResult, RateType


class TwelveDataSource(BaseSource):

    def __init__(self, api_key: str = "", timeout: float = 30.0):
        super().__init__(
            name="twelvedata",
            base_url="https://api.twelvedata.com",
            api_key=api_key,
            timeout=timeout,
            rate_limit=8
        )
        self.client = httpx.AsyncClient(timeout=timeout)

    async def fetch_rates(self, base: str, quotes: List[str]) -> CollectionResult:
        start_time = datetime.utcnow()
        errors = []
        rates = []

        if not self.api_key:
            errors.append("Twelve Data API key required")
            return CollectionResult(
                success=False,
                rates=[],
                errors=errors,
                source=self.name,
                duration_ms=0,
                timestamp=datetime.utcnow()
            )

        try:
            symbols = []
            for quote in quotes:
                if base == "BRL":
                    symbols.append(f"{quote}/{base}")
                else:
                    symbols.append(f"{base}/{quote}")

            symbols_str = ",".join(symbols)
            url = f"{self.base_url}/price"

            self._rate_limit_wait()
            response = await self.client.get(url, params={
                "symbol": symbols_str,
                "apikey": self.api_key
            })
            response.raise_for_status()
            data = response.json()

            for quote, symbol in zip(quotes, symbols):
                if symbol in data:
                    try:
                        price_data = data[symbol]
                        price = Decimal(str(price_data.get("price", 0)))

                        if price <= 0:
                            continue

                        if base == "BRL":
                            price = Decimal("1") / price

                        exchange_rate = self._create_rate(
                            base=base,
                            quote=quote,
                            rate=float(price),
                            rate_type=RateType.COMMERCIAL,
                            raw_data=price_data
                        )
                        rates.append(exchange_rate)

                    except (ValueError, KeyError, TypeError):
                        continue

        except httpx.HTTPStatusError as e:
            errors.append(f"HTTP {e.response.status_code}: {e.response.text}")
        except httpx.RequestError as e:
            errors.append(f"Request error: {str(e)}")
        except Exception as e:
            errors.append(f"Unexpected error: {str(e)}")

        duration_ms = (datetime.utcnow() - start_time).total_seconds() * 1000

        return CollectionResult(
            success=len(errors) == 0,
            rates=rates,
            errors=errors,
            source=self.name,
            duration_ms=duration_ms,
            timestamp=datetime.utcnow()
        )

    def parse_response(self, response: Dict[str, Any], base: str, quotes: List[str]) -> List[ExchangeRate]:
        return []


    async def fetch_time_series(
        self,
        base: str,
        quote: str,
        interval: str = "1min",
        outputsize: int = 100,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> List[ExchangeRate]:
        rates = []

        if not self.api_key:
            return rates

        try:
            symbol = f"{base}/{quote}" if base != "BRL" else f"{quote}/{base}"

            params = {
                "symbol": symbol,
                "interval": interval,
                "outputsize": outputsize,
                "apikey": self.api_key
            }
            if start_date:
                params["start_date"] = start_date
            if end_date:
                params["end_date"] = end_date

            self._rate_limit_wait()
            response = await self.client.get(f"{self.base_url}/time_series", params=params)
            response.raise_for_status()
            data = response.json()

            if "values" in data:
                for item in data["values"]:
                    try:
                        close = Decimal(str(item.get("close", 0)))
                        if close <= 0:
                            continue

                        timestamp = datetime.strptime(item["datetime"], "%Y-%m-%d %H:%M:%S")

                        rate = close
                        if base == "BRL":
                            rate = Decimal("1") / close

                        exchange_rate = self._create_rate(
                            base=base,
                            quote=quote,
                            rate=float(rate),
                            rate_type=RateType.COMMERCIAL,
                            raw_data=item
                        )
                        exchange_rate.timestamp = timestamp
                        rates.append(exchange_rate)

                    except (ValueError, KeyError, TypeError):
                        continue

        except Exception:
            pass

        return rates

    async def close(self):
        await self.client.aclose()

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()