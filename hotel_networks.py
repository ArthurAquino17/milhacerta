from __future__ import annotations

from typing import Any

from hotel_database import HOTEL_PROGRAMS, hotel_database_summary, list_hotel_programs, recommend_hotel_programs


HOTEL_NETWORKS = HOTEL_PROGRAMS


def list_hotel_networks(query: str = "", region: str = "", goal: str = "", point_model: str = "") -> list[dict[str, Any]]:
    return list_hotel_programs(query=query, region=region, goal=goal, point_model=point_model)


def recommend_hotel_networks(region: str, goal: str, nights: int, booking_channel: str) -> list[dict[str, Any]]:
    return recommend_hotel_programs(region, goal, nights, booking_channel)
