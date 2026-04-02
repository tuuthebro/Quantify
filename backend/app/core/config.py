from pydantic_settings import BaseSettings
from pathlib import Path


class Settings(BaseSettings):
    app_name: str = "Quantify Alpha Engine"
    debug: bool = True
    database_url: str = "sqlite:///./quantify.db"
    data_dir: str = str(Path(__file__).parents[3] / "data")
    default_universe: list[str] = [
        "SPY", "QQQ", "AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "META",
        "JPM", "GS", "BAC", "XOM", "CVX", "JNJ", "UNH", "PG", "KO",
    ]
    default_start: str = "2018-01-01"
    transaction_cost_bps: float = 5.0   # one-way basis points
    slippage_bps: float = 2.0

    class Config:
        env_file = ".env"


settings = Settings()
