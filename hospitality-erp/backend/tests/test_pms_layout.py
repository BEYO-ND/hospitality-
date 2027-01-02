"""Integration test: room planner layout save/restore and validation.

Needs the local PostgreSQL database with migrations applied (including 0052).
"""
import asyncio
import uuid
from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import text
from fastapi import HTTPException

from app.db import get_session_factory
from app.models.guests import GuestProfile
from app.models.identity import User
from app.models.organization import Organization, Property
from app.models.pms import AccommodationCategory, AccommodationUnit
from app.models.pms_reservation import Reservation
from app.models.tenancy import Tenant
from app.services import pms_layout as layout_service
from app.tenant_context import tenant_session


async def _schema_ready() -> bool:
    try:
        async with get_session_factory()() as session:
            await session.execute(text("SELECT building_id FROM pms.accommodation_unit LIMIT 0"))
            await session.execute(text("SELECT id FROM pms.room_layout LIMIT 0"))
        return True
    except Exception:
        return False


async def _scenario() -> None:
    suffix = uuid.uuid4().hex[:8]
    t1 = uuid.uuid4()
    u1 = uuid.uuid4()

    async with get_session_factory()() as session:
        session.add(Tenant(id=t1, code=f"layout-{suffix}", name="Layout Tenant", region_code="eu-west", currency_code="EUR"))
        session.add(User(id=u1, email=f"layout-{suffix}@example.com", display_name="Layout User"))
        await session.commit()

    async with tenant_session(t1) as session:
        org = Organization(tenant_id=t1, code="org", name="Org", organization_type="operating", created_by=u1)
        session.add(org)
        await session.flush()
        prop = Property(tenant_id=t1, organization_id=org.id, code="P1", name="Hotel", property_type="hotel", created_by=u1)
        session.add(prop)
        await session.flush()
        cat = AccommodationCategory(tenant_id=t1, property_id=prop.id, code="DLX", name="Deluxe", category_type="room", created_by=u1)
        session.add(cat)
        await session.flush()
        room1 = AccommodationUnit(tenant_id=t1, property_id=prop.id, accommodation_category_id=cat.id, code="101", created_by=u1)
        room2 = AccommodationUnit(tenant_id=t1, property_id=prop.id, accommodation_category_id=cat.id, code="102", created_by=u1)
        session.add_all([room1, room2])
        await session.flush()
        guest = GuestProfile(tenant_id=t1, guest_type="individual", first_name="Test", last_name="Guest", created_by=u1)
        session.add(guest)
        await session.flush()
        session.add(Reservation(
            tenant_id=t1, property_id=prop.id, code=f"R-{suffix}", guest_profile_id=guest.id,
            accommodation_category_id=cat.id, accommodation_unit_id=room1.id, status_code="confirmed",
            check_in_date=date(2026, 12, 10), check_out_date=date(2026, 12, 12),
            base_amount=Decimal("100.00"), total_amount=Decimal("100.00"), created_by=u1,
        ))
        await session.flush()

        # save layout
        layout = await layout_service.save_layout(session, tenant_id=t1, user_id=u1, payload={
            "property_id": prop.id,
            "building_id": None,
            "floor_id": None,
            "scope_type": "property",
            "name": "Main layout",
            "status": "draft",
            "canvas_width": 1600,
            "canvas_height": 900,
            "grid_size": 10,
            "elements": [
                {"element_type": "room", "ref_type": "room", "ref_id": room1.id, "label": "101", "x": 10, "y": 10, "width": 120, "height": 80, "rotation": 0, "z_index": 1, "shape": "rect", "style": {}, "points": None, "locked": False, "visible": True},
                {"element_type": "room", "ref_type": "room", "ref_id": room2.id, "label": "102", "x": 140, "y": 10, "width": 120, "height": 80, "rotation": 0, "z_index": 2, "shape": "rect", "style": {}, "points": None, "locked": False, "visible": True},
            ],
        })
        assert layout.name == "Main layout"
        assert layout.version_no == 1

        fetched = await layout_service.get_layout(session, property_id=prop.id, scope_type="property", building_id=None, floor_id=None)
        assert fetched is not None
        elements = await layout_service.list_layout_elements(session, fetched.id)
        assert len(elements) == 2

        # duplicate room placement rejected
        with pytest.raises(HTTPException) as exc:
            await layout_service.save_layout(session, tenant_id=t1, user_id=u1, payload={
                "property_id": prop.id, "building_id": None, "floor_id": None, "scope_type": "property",
                "name": "Bad", "status": "draft", "canvas_width": 1600, "canvas_height": 900, "grid_size": 10,
                "elements": [
                    {"element_type": "room", "ref_type": "room", "ref_id": room1.id, "label": "101", "x": 0, "y": 0, "width": 120, "height": 80, "rotation": 0, "z_index": 1, "shape": "rect", "style": {}, "points": None, "locked": False, "visible": True},
                    {"element_type": "room", "ref_type": "room", "ref_id": room1.id, "label": "101 dup", "x": 50, "y": 50, "width": 120, "height": 80, "rotation": 0, "z_index": 2, "shape": "rect", "style": {}, "points": None, "locked": False, "visible": True},
                ],
            })
        assert exc.value.status_code == 409

        # update layout and create version 2
        layout2 = await layout_service.save_layout(session, tenant_id=t1, user_id=u1, payload={
            "property_id": prop.id, "building_id": None, "floor_id": None, "scope_type": "property",
            "name": "Main layout v2", "status": "published", "canvas_width": 1600, "canvas_height": 900, "grid_size": 10,
            "elements": [
                {"element_type": "room", "ref_type": "room", "ref_id": room1.id, "label": "101", "x": 20, "y": 20, "width": 120, "height": 80, "rotation": 0, "z_index": 1, "shape": "rect", "style": {}, "points": None, "locked": False, "visible": True},
            ],
        })
        assert layout2.version_no == 2
        assert layout2.status == "published"

        versions = await layout_service.list_layout_versions(session, layout2.id)
        assert [v.version_no for v in versions] == [2, 1]

        # restore version 1
        restored = await layout_service.restore_layout_version(session, layout_id=layout2.id, version_no=1, user_id=u1)
        assert restored.version_no == 3
        assert restored.status == "draft"
        restored_elements = await layout_service.list_layout_elements(session, restored.id)
        assert len(restored_elements) == 2

        # planner board
        board = await layout_service.planner_board(session, property_id=prop.id, date_from=date(2026, 12, 9), date_to=date(2026, 12, 13))
        assert len(board["rooms"]) == 2
        codes = {r["code"] for r in board["rooms"]}
        assert codes == {"101", "102"}
        assert len(board["reservations"]) == 1

    # cleanup best-effort
    async with get_session_factory()() as session:
        await session.execute(text("DELETE FROM pms.room_layout WHERE tenant_id = :t"), {"t": t1})
        await session.execute(text("DELETE FROM pms.reservation WHERE tenant_id = :t"), {"t": t1})
        await session.execute(text("DELETE FROM pms.accommodation_unit WHERE tenant_id = :t"), {"t": t1})
        await session.execute(text("DELETE FROM pms.accommodation_category WHERE tenant_id = :t"), {"t": t1})
        await session.execute(text("DELETE FROM crm.guest_profile WHERE tenant_id = :t"), {"t": t1})
        await session.execute(text("DELETE FROM org.property WHERE tenant_id = :t"), {"t": t1})
        await session.execute(text("DELETE FROM org.organization WHERE tenant_id = :t"), {"t": t1})
        await session.execute(text("DELETE FROM tenancy.tenant WHERE id = :t"), {"t": t1})
        await session.execute(text("DELETE FROM iam.user WHERE id = :u"), {"u": u1})
        await session.commit()


def test_room_layout_save_restore_and_planner_board() -> None:
    if not asyncio.run(_schema_ready()):
        pytest.skip("room planner schema (0052_room_planner_layouts) not applied to configured test DB")
    asyncio.run(_scenario())
