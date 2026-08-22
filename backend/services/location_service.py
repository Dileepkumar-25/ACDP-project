"""
Location Service Module
Manages camera geocoordinates, OpenStreetMap/Google Maps deep-link generation, and emergency zone lookups.
"""

from typing import Dict, Any, Optional
from backend.utils.logger import logger

class LocationService:
    """Provides geospatial helper utilities for accident incident dispatch."""

    @staticmethod
    def get_osm_url(latitude: float, longitude: float, zoom: int = 17) -> str:
        """Generates an OpenStreetMap URL for the given coordinates."""
        return f"https://www.openstreetmap.org/?mlat={latitude}&mlon={longitude}#map={zoom}/{latitude}/{longitude}"

    @staticmethod
    def get_google_maps_url(latitude: float, longitude: float) -> str:
        """Generates a Google Maps directions/location URL."""
        return f"https://www.google.com/maps/search/?api=1&query={latitude},{longitude}"

    @staticmethod
    def format_coordinates(latitude: float, longitude: float) -> str:
        """Formats lat/lon to human readable coordinate string."""
        lat_dir = "N" if latitude >= 0 else "S"
        lon_dir = "E" if longitude >= 0 else "W"
        return f"{abs(latitude):.4f}° {lat_dir}, {abs(longitude):.4f}° {lon_dir}"

    @staticmethod
    def get_nearest_dispatch_unit(latitude: float, longitude: float) -> Dict[str, Any]:
        """Returns simulated nearest police & medical emergency response center info."""
        return {
            "police_station": "Central Traffic Police HQ",
            "dispatch_contact": "Emergency Operations Center (Dial 100 / 112)",
            "estimated_eta_minutes": 6,
            "nearby_hospital": "District Emergency Medical Trauma Care"
        }

location_service = LocationService()
