"""Pydantic request and response schemas for AeroNagar API."""

from typing import Literal
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict


DroneStatus = Literal["ACTIVE", "READY", "CHARGING", "MAINTENANCE"]
MissionStatus = Literal["PLANNED", "IN_PROGRESS", "COMPLETED", "ABORTED"]
Day3MissionStatus = Literal["PENDING", "ASSIGNED", "IN_PROGRESS", "COMPLETED", "ABORTED"]
MissionPriority = Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]
SeverityLevel = Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]


class Waypoint(BaseModel):
    lat: float = Field(..., ge=-90, le=90)
    lng: float = Field(..., ge=-180, le=180)


class DroneCreate(BaseModel):
    drone_code: str = Field(..., min_length=3, max_length=32)
    name: str = Field(..., min_length=2, max_length=100)
    model: str = Field(..., min_length=2, max_length=100)
    payload: str = Field(..., min_length=2, max_length=120)
    status: DroneStatus = "READY"
    battery_pct: int = Field(100, ge=0, le=100)
    flight_hours: float = Field(0.0, ge=0.0)
    max_wind_mps: float = Field(12.0, ge=1.0, le=35.0)
    assigned_zone: str = Field(..., min_length=2, max_length=32)
    latitude: float = Field(16.5131, ge=-90, le=90)
    longitude: float = Field(80.5165, ge=-180, le=180)
    altitude_m: float = Field(0.0, ge=0.0, le=500.0)
    last_maintenance: str = "2026-11-29"


class DroneUpdate(BaseModel):
    status: DroneStatus | None = None
    battery_pct: int | None = Field(None, ge=0, le=100)
    assigned_zone: str | None = None
    latitude: float | None = Field(None, ge=-90, le=90)
    longitude: float | None = Field(None, ge=-180, le=180)
    altitude_m: float | None = Field(None, ge=0.0, le=500.0)


class MissionCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=160)
    mission_type: str = Field(..., min_length=3, max_length=60)
    zone_id: str = Field(..., min_length=2, max_length=32)
    drone_code: str = Field(..., min_length=3, max_length=32)
    altitude_m: float = Field(75.0, ge=10.0, le=200.0)
    speed_mps: float = Field(9.0, ge=1.0, le=25.0)
    scheduled_at: str = "2026-11-30T09:00:00"
    waypoints: list[Waypoint] = Field(..., min_length=2)


class MissionStatusUpdate(BaseModel):
    status: MissionStatus
    progress_pct: int | None = Field(None, ge=0, le=100)


class ConstructionSiteUpdate(BaseModel):
    actual_pct: float = Field(..., ge=0.0, le=100.0)
    status: Literal["ON_TRACK", "AHEAD", "AT_RISK", "DELAYED"]
    notes: str = Field("", max_length=500)
    last_survey_date: str | None = None


class SafetyAlertCreate(BaseModel):
    alert_type: str = Field(..., min_length=3, max_length=60)
    severity: SeverityLevel
    zone_id: str = Field(..., min_length=2, max_length=32)
    drone_code: str | None = None
    title: str = Field(..., min_length=3, max_length=160)
    description: str = Field(..., min_length=3, max_length=600)
    latitude: float = Field(16.5131, ge=-90, le=90)
    longitude: float = Field(80.5165, ge=-180, le=180)


class InspectionStatusUpdate(BaseModel):
    status: Literal["OPEN", "ACKNOWLEDGED", "RESOLVED"]


class BoundaryAnalysisCreate(BaseModel):
    boundary_id: str | None = Field(None, min_length=2, max_length=32)
    asset_name: str = Field(..., min_length=2, max_length=160)
    authorized_polygon: list[list[float]] = Field(default_factory=list, min_length=3, max_length=500)
    observed_polygon: list[list[float]] = Field(..., min_length=3, max_length=500)


class AirspaceRouteCheckRequest(BaseModel):
    altitude_m: float = Field(75.0, ge=0.0, le=300.0)
    waypoints: list[Waypoint] = Field(..., min_length=2, max_length=100)


class MissionSafetyValidationRequest(BaseModel):
    minimum_battery_pct: int = Field(25, ge=1, le=100)


class DeliveryCreate(BaseModel):
    medicine_name: str = Field(..., min_length=2, max_length=160)
    package_description: str = Field(..., min_length=2, max_length=500)
    pickup_location: str = Field(..., min_length=2, max_length=255)
    destination_location: str = Field(..., min_length=2, max_length=255)
    recipient_details: str = Field(..., min_length=2, max_length=255)
    priority: MissionPriority = "MEDIUM"
    requested_delivery_time: str = Field(..., min_length=4, max_length=64)
    mission_id: int | None = None


class DeliveryAssignment(BaseModel):
    mission_id: int | None = None
    drone_id: int
    operator_name: str = Field(..., min_length=2, max_length=120)


class DeliveryStatusUpdate(BaseModel):
    status: Literal["FAILED", "CANCELLED"]
    reason: str = Field(..., min_length=2, max_length=500)


class DeliveryStartRequest(BaseModel):
    minimum_battery_pct: int = Field(25, ge=1, le=100)


class GeofenceCheckRequest(BaseModel):
    altitude_m: float = Field(75.0, ge=0.0, le=300.0)
    waypoints: list[Waypoint] = Field(..., min_length=1)
    wind_mps: float = Field(6.5, ge=0.0, le=35.0)
    battery_pct: int = Field(85, ge=0, le=100)


class Day2DroneBase(BaseModel):
    drone_code: str = Field(..., min_length=2, max_length=32)
    name: str = Field(..., min_length=2, max_length=120)
    model: str = Field(..., min_length=2, max_length=120)
    status: Literal["ACTIVE", "IDLE", "MAINTENANCE"] = "IDLE"
    battery_level: int = Field(100, ge=0, le=100)
    latitude: float = Field(16.5131, ge=-90, le=90)
    longitude: float = Field(80.5165, ge=-180, le=180)


class Day2DroneCreate(Day2DroneBase):
    pass


class Day2DroneRead(Day2DroneBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    last_seen: datetime


class Day2MissionCreate(BaseModel):
    mission_code: str = Field(..., min_length=2, max_length=32)
    title: str = Field(..., min_length=3, max_length=160)
    mission_type: str = Field(..., min_length=2, max_length=80)
    status: Day3MissionStatus = "PENDING"
    priority: MissionPriority = "MEDIUM"
    assigned_drone_id: int | None = None
    operator_name: str = Field("", max_length=120)
    start_location: str = Field(..., min_length=2, max_length=255)
    destination: str = Field(..., min_length=2, max_length=255)
    route: list[Waypoint] = Field(default_factory=list, max_length=20)


class Day2MissionRead(BaseModel):
    id: int
    mission_code: str
    title: str
    mission_type: str
    status: Day3MissionStatus
    priority: MissionPriority
    assigned_drone_id: int | None
    operator_name: str
    start_location: str
    destination: str
    created_at: datetime
    route: list[Waypoint]
    progress_pct: int
    telemetry: dict


class MissionAssignmentCreate(BaseModel):
    drone_id: int


class MissionStatusUpdateDay3(BaseModel):
    status: Day3MissionStatus


class MissionSimulationRead(BaseModel):
    mission: Day2MissionRead
    simulation: dict


class Day2AlertRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    description: str
    severity: str
    status: str
    created_at: datetime
