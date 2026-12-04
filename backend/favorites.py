"""Favorites storage: DynamoDB in production, an in-memory store for quick demos.

DynamoDB table design
---------------------
Table:   LynchFavorites
  Partition key: ticker (S)          -> one item per favorited stock
GSI:     sector-index
  Partition key: sector (S)          -> lets us query "all Technology favorites"
  Sort key:      ticker (S)          -> results come back sorted by ticker
  Projection:    ALL

Without the GSI, filtering by sector would need a full table Scan plus a filter,
which reads every item. With it, a Query reads only the matching sector.
"""
import os
from datetime import datetime, timezone

import boto3
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

TABLE_NAME = os.getenv("DYNAMODB_TABLE", "LynchFavorites")
SECTOR_INDEX = "sector-index"
UNKNOWN_SECTOR = "Unknown"


def make_item(stock):
    """Build the item we store for a favorite from a get_stock_metrics() result.

    Only identity fields are stored. Metrics change daily, so they're fetched
    live when favorites are listed.
    """
    return {
        "ticker": stock["ticker"],
        "name": stock.get("name") or stock["ticker"],
        "sector": stock.get("sector") or UNKNOWN_SECTOR,
        "industry": stock.get("industry") or UNKNOWN_SECTOR,
        "added_at": datetime.now(timezone.utc).isoformat(),
    }


class MemoryFavoritesStore:
    """Same interface as DynamoFavoritesStore, kept in a dict. Data resets on restart."""

    def __init__(self):
        self._items = {}

    def add(self, item):
        self._items[item["ticker"]] = dict(item)
        return item

    def remove(self, ticker):
        return self._items.pop(ticker, None) is not None

    def get(self, ticker):
        return self._items.get(ticker)

    def list(self, sector=None):
        items = self._items.values()
        if sector:
            items = [i for i in items if i["sector"] == sector]
        return sorted(items, key=lambda i: i["ticker"])


class DynamoFavoritesStore:
    """Favorites stored in a DynamoDB table with a GSI on sector."""

    def __init__(self, table_name=TABLE_NAME, resource=None):
        self.resource = resource or boto3.resource(
            "dynamodb",
            region_name=os.getenv("AWS_REGION", "us-east-1"),
            endpoint_url=os.getenv("DYNAMODB_ENDPOINT") or None,  # set for DynamoDB Local
        )
        self.table_name = table_name
        self.table = self.resource.Table(table_name)

    def ensure_table(self):
        """Create the table and GSI if they don't exist yet."""
        try:
            self.table.load()
            return
        except ClientError as e:
            if e.response["Error"]["Code"] != "ResourceNotFoundException":
                raise
        self.table = self.resource.create_table(
            TableName=self.table_name,
            KeySchema=[{"AttributeName": "ticker", "KeyType": "HASH"}],
            AttributeDefinitions=[
                {"AttributeName": "ticker", "AttributeType": "S"},
                {"AttributeName": "sector", "AttributeType": "S"},
            ],
            GlobalSecondaryIndexes=[
                {
                    "IndexName": SECTOR_INDEX,
                    "KeySchema": [
                        {"AttributeName": "sector", "KeyType": "HASH"},
                        {"AttributeName": "ticker", "KeyType": "RANGE"},
                    ],
                    "Projection": {"ProjectionType": "ALL"},
                }
            ],
            BillingMode="PAY_PER_REQUEST",
        )
        self.table.wait_until_exists()

    def add(self, item):
        self.table.put_item(Item=item)
        return item

    def remove(self, ticker):
        response = self.table.delete_item(Key={"ticker": ticker}, ReturnValues="ALL_OLD")
        return "Attributes" in response

    def get(self, ticker):
        return self.table.get_item(Key={"ticker": ticker}).get("Item")

    def list(self, sector=None):
        if sector:
            kwargs = {"IndexName": SECTOR_INDEX, "KeyConditionExpression": Key("sector").eq(sector)}
            fetch = self.table.query
        else:
            kwargs = {}
            fetch = self.table.scan

        items = []
        while True:
            page = fetch(**kwargs)
            items.extend(page.get("Items", []))
            if "LastEvaluatedKey" not in page:
                break
            kwargs["ExclusiveStartKey"] = page["LastEvaluatedKey"]
        return sorted(items, key=lambda i: i["ticker"])


def create_store():
    """Pick the store from the FAVORITES_BACKEND env var: 'dynamodb' (default) or 'memory'."""
    if os.getenv("FAVORITES_BACKEND", "dynamodb").lower() == "memory":
        return MemoryFavoritesStore()
    store = DynamoFavoritesStore()
    store.ensure_table()
    return store
