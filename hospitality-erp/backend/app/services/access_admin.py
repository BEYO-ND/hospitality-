"""Access administration services (roles, memberships, role assignment)."""
import uuid
from datetime import datetime, timezone

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.identity import (
    Permission,
    Role,
    RolePermission,
    TenantInvitation,
    TenantMembership,
    TenantMembershipRole,
    User,
    UserCredential,
)
from app.models.organization import Department
from app.permissions import ensure_api_permissions
from app.services.audit import record_audit
from app.services.auth import hash_password, revoke_all_for_membership


async def _validate_department(session: AsyncSession, tenant_id: uuid.UUID, department_id: uuid.UUID | None) -> None:
    """Department is property-scoped, so the tenant check happens here."""
    if department_id is None:
        return
    exists = (
        await session.execute(select(Department.id).where(Department.tenant_id == tenant_id, Department.id == department_id))
    ).scalar_one_or_none()
    if exists is None:
        raise ValueError("Unknown department for tenant")

async def create_role(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    code: str,
    name: str,
    description: str | None,
    created_by: uuid.UUID,
) -> Role:
    role = Role(tenant_id=tenant_id, code=code, name=name, description=description, created_by=created_by)
    session.add(role)
    await session.flush()
    return role


async def list_permissions(session: AsyncSession, *, limit: int = 100, offset: int = 0) -> list[Permission]:
    return list(
        (await session.execute(select(Permission).order_by(Permission.code).limit(limit).offset(offset)))
        .scalars()
        .all()
    )


async def list_memberships(
    session: AsyncSession, *, department_id: uuid.UUID | None = None, limit: int = 100, offset: int = 0
) -> list[TenantMembership]:
    query = (
        select(TenantMembership)
        .order_by(TenantMembership.created_at, TenantMembership.id)
        .limit(limit)
        .offset(offset)
    )
    if department_id is not None:
        query = query.where(TenantMembership.department_id == department_id)
    return list(
        (
            await session.execute(query)
        )
        .scalars()
        .all()
    )


async def assign_membership_roles(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    membership_id: uuid.UUID,
    role_ids: list[uuid.UUID],
    assigned_by: uuid.UUID,
) -> list[TenantMembershipRole]:
    """Make the active role set exactly `role_ids` (adds, reactivates, revokes)."""
    membership = (
        await session.execute(
            select(TenantMembership.id).where(
                TenantMembership.id == membership_id,
                TenantMembership.tenant_id == tenant_id,
            )
        )
    ).first()
    if membership is None:
        raise LookupError("Membership not found in tenant")

    wanted = set(role_ids)
    if wanted:
        valid = set(
            (
                await session.execute(select(Role.id).where(Role.tenant_id == tenant_id, Role.id.in_(wanted)))
            ).scalars().all()
        )
        if valid != wanted:
            raise ValueError("Unknown role for tenant")

    now = datetime.now(timezone.utc)
    revoked_any = False
    existing = list(
        (
            await session.execute(
                select(TenantMembershipRole).where(TenantMembershipRole.membership_id == membership_id)
            )
        )
        .scalars()
        .all()
    )
    by_role = {row.role_id: row for row in existing}
    for role_id in wanted:
        row = by_role.get(role_id)
        if row is None:
            session.add(
                TenantMembershipRole(
                    tenant_id=tenant_id,
                    membership_id=membership_id,
                    role_id=role_id,
                    assigned_by=assigned_by,
                    assigned_at=now,
                )
            )
        elif row.status != "active":
            row.status = "active"
            row.revoked_at = None
            row.assigned_at = now
            row.assigned_by = assigned_by
    for role_id, row in by_role.items():
        if role_id not in wanted and row.status == "active":
            row.status = "inactive"
            row.revoked_at = now
            revoked_any = True
    await session.flush()
    if revoked_any:
        # Permissions are resolved per request, but a session must not outlive
        # a role it was opened with.
        await revoke_all_for_membership(session, membership_id)
    return list(
        (
            await session.execute(
                select(TenantMembershipRole).where(TenantMembershipRole.membership_id == membership_id)
            )
        )
        .scalars()
        .all()
    )


async def set_membership_status(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    membership_id: uuid.UUID,
    status_value: str,
    actor_id: uuid.UUID,
    scope_department_id: uuid.UUID | None = None,
) -> tuple[TenantMembership, int]:
    """Activate, suspend or remove a membership; non-active revokes its sessions."""
    if status_value not in ("active", "suspended", "removed"):
        raise ValueError("Status must be active, suspended or removed")
    membership = await session.get(TenantMembership, membership_id)
    if membership is None or membership.tenant_id != tenant_id:
        raise LookupError("Membership not found in tenant")
    if scope_department_id is not None and membership.department_id != scope_department_id:
        raise LookupError("Membership not found in tenant")
    if membership.user_id == actor_id and status_value != "active":
        raise ValueError("You cannot deactivate your own membership")
    membership.status = status_value
    revoked = 0
    if status_value != "active":
        revoked = await revoke_all_for_membership(session, membership_id)
    await session.flush()
    return membership, revoked


async def update_role(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    role_id: uuid.UUID,
    name: str | None = None,
    description: str | None = None,
    status_value: str | None = None,
) -> Role:
    """Rename a role or activate/deactivate it (system roles stay active)."""
    role = await session.get(Role, role_id)
    if role is None or role.tenant_id != tenant_id:
        raise LookupError("Role not found in tenant")
    if status_value is not None:
        if status_value not in ("active", "inactive"):
            raise ValueError("Status must be active or inactive")
        if role.is_system and status_value != "active":
            raise ValueError("A system role cannot be deactivated")
        role.status = status_value
    if name is not None:
        role.name = name
    if description is not None:
        role.description = description
    await session.flush()
    return role


async def ensure_tenant_admin(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    email: str,
    password: str,
    display_name: str | None = None,
    role_ids: list[uuid.UUID] | None = None,
    department_id: uuid.UUID | None = None,
    job_title: str | None = None,
    actor_id: uuid.UUID,
) -> dict:
    """Create or reuse a user, make them an active member and grant admin roles.

    Runs in the tenant's RLS context, normally triggered by a platform admin.
    An existing user keeps their password; the administrator role (used when no
    roles are given) receives the whole API permission catalog.
    """
    email = email.strip().lower()
    now = datetime.now(timezone.utc)

    user = (await session.execute(select(User).where(User.email == email))).scalars().first()
    created_user = False
    if user is None:
        user = User(email=email, display_name=display_name or email.split("@")[0])
        session.add(user)
        await session.flush()
        session.add(
            UserCredential(user_id=user.id, password_hash=hash_password(password), password_changed_at=now)
        )
        created_user = True

    membership = (
        await session.execute(
            select(TenantMembership).where(
                TenantMembership.tenant_id == tenant_id, TenantMembership.user_id == user.id
            )
        )
    ).scalars().first()
    await _validate_department(session, tenant_id, department_id)
    if membership is None:
        membership = TenantMembership(
            tenant_id=tenant_id,
            user_id=user.id,
            status="active",
            joined_at=now,
            department_id=department_id,
            job_title=job_title,
            created_by=actor_id,
        )
        session.add(membership)
        await session.flush()
    else:
        if membership.status != "active":
            membership.status = "active"
            membership.joined_at = membership.joined_at or now
        if department_id is not None:
            membership.department_id = department_id
        if job_title is not None:
            membership.job_title = job_title

    wanted = list(role_ids or [])
    if wanted:
        valid = set(
            (
                await session.execute(select(Role.id).where(Role.tenant_id == tenant_id, Role.id.in_(wanted)))
            ).scalars().all()
        )
        if valid != set(wanted):
            raise ValueError("Unknown role for tenant")
    else:
        role = (
            await session.execute(select(Role).where(Role.tenant_id == tenant_id, Role.code == "administrator"))
        ).scalars().first()
        if role is None:
            role = Role(tenant_id=tenant_id, code="administrator", name="Administrator", created_by=actor_id)
            session.add(role)
            await session.flush()
        granted = set(
            (
                await session.execute(select(RolePermission.permission_id).where(RolePermission.role_id == role.id))
            ).scalars().all()
        )
        for permission_id in await ensure_api_permissions(session):
            if permission_id not in granted:
                session.add(
                    RolePermission(
                        tenant_id=tenant_id,
                        role_id=role.id,
                        permission_id=permission_id,
                        created_by=actor_id,
                    )
                )
        wanted = [role.id]

    existing_roles = set(
        (
            await session.execute(
                select(TenantMembershipRole.role_id).where(
                    TenantMembershipRole.membership_id == membership.id, TenantMembershipRole.status == "active"
                )
            )
        ).scalars().all()
    )
    rows = await assign_membership_roles(
        session,
        tenant_id=tenant_id,
        membership_id=membership.id,
        role_ids=sorted(existing_roles | set(wanted)),
        assigned_by=actor_id,
    )
    active_roles = [str(row.role_id) for row in rows if row.status == "active"]
    await record_audit(
        session,
        tenant_id=tenant_id,
        action_code="platform.tenant_admin.ensured",
        actor_id=actor_id,
        resource_type="tenant_membership",
        resource_id=membership.id,
        details={"email": email, "created_user": created_user, "role_ids": active_roles},
    )
    return {
        "user_id": str(user.id),
        "email": email,
        "membership_id": str(membership.id),
        "created_user": created_user,
        "roles": active_roles,
    }


async def create_tenant_user(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    email: str,
    password: str,
    display_name: str | None = None,
    role_ids: list[uuid.UUID] | None = None,
    department_id: uuid.UUID | None = None,
    job_title: str | None = None,
    actor_id: uuid.UUID,
) -> dict:
    """Create a global user (with credential) and an active membership here.

    Unlike an invitation this creates the account itself; an existing email is
    rejected so an administrator can never reset someone's password by accident.
    """
    email = email.strip().lower()
    now = datetime.now(timezone.utc)
    existing = (await session.execute(select(User).where(User.email == email))).scalars().first()
    if existing is not None:
        raise ValueError("A user with this email already exists")

    user = User(email=email, display_name=display_name or email.split("@")[0])
    session.add(user)
    await session.flush()
    session.add(UserCredential(user_id=user.id, password_hash=hash_password(password), password_changed_at=now))
    await _validate_department(session, tenant_id, department_id)
    membership = TenantMembership(
        tenant_id=tenant_id,
        user_id=user.id,
        status="active",
        joined_at=now,
        department_id=department_id,
        job_title=job_title,
        created_by=actor_id,
    )
    session.add(membership)
    await session.flush()

    rows = []
    if role_ids:
        valid = set(
            (
                await session.execute(select(Role.id).where(Role.tenant_id == tenant_id, Role.id.in_(role_ids)))
            ).scalars().all()
        )
        if valid != set(role_ids):
            raise ValueError("Unknown role for tenant")
        rows = await assign_membership_roles(
            session,
            tenant_id=tenant_id,
            membership_id=membership.id,
            role_ids=role_ids,
            assigned_by=actor_id,
        )

    active_roles = [str(row.role_id) for row in rows if row.status == "active"]
    await record_audit(
        session,
        tenant_id=tenant_id,
        action_code="identity.user.created",
        actor_id=actor_id,
        resource_type="tenant_membership",
        resource_id=membership.id,
        details={"email": email, "role_ids": active_roles},
    )
    return {
        "user_id": str(user.id),
        "email": email,
        "membership_id": str(membership.id),
        "roles": active_roles,
    }


async def get_tenant_user(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    membership_id: uuid.UUID,
    scope_department_id: uuid.UUID | None = None,
) -> dict:
    """One member of this tenant with profile and active roles (RLS-scoped)."""
    membership = await session.get(TenantMembership, membership_id)
    if membership is None or membership.tenant_id != tenant_id:
        raise LookupError("Membership not found in tenant")
    if scope_department_id is not None and membership.department_id != scope_department_id:
        raise LookupError("Membership not found in tenant")
    user = await session.get(User, membership.user_id)
    roles = (
        await session.execute(
            select(TenantMembershipRole).where(
                TenantMembershipRole.membership_id == membership_id,
                TenantMembershipRole.status == "active",
            )
        )
    ).scalars().all()
    return {
        "membership_id": str(membership.id),
        "user_id": str(membership.user_id),
        "email": user.email if user else None,
        "display_name": user.display_name if user else None,
        "status": membership.status,
        "department_id": str(membership.department_id) if membership.department_id else None,
        "job_title": membership.job_title,
        "roles": [str(row.role_id) for row in roles],
    }


async def update_tenant_user(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    membership_id: uuid.UUID,
    scope_department_id: uuid.UUID | None = None,
    display_name: str | None = None,
    department_id: uuid.UUID | None = None,
    job_title: str | None = None,
    actor_id: uuid.UUID,
) -> dict:
    """Update a member's profile, department or job title (email/password have own flows)."""
    membership = await session.get(TenantMembership, membership_id)
    if membership is None or membership.tenant_id != tenant_id:
        raise LookupError("Membership not found in tenant")
    if scope_department_id is not None and membership.department_id != scope_department_id:
        raise LookupError("Membership not found in tenant")
    user = await session.get(User, membership.user_id)
    if user is None:
        raise LookupError("User not found")
    await _validate_department(session, tenant_id, department_id)
    if display_name is not None:
        user.display_name = display_name
    if department_id is not None:
        membership.department_id = department_id
    if job_title is not None:
        membership.job_title = job_title
    await session.flush()
    await record_audit(
        session,
        tenant_id=tenant_id,
        action_code="identity.user.updated",
        actor_id=actor_id,
        resource_type="user",
        resource_id=user.id,
        details={
            "display_name": display_name,
            "department_id": str(department_id) if department_id else None,
            "job_title": job_title,
        },
    )
    return {
        "user_id": str(user.id),
        "display_name": user.display_name,
        "department_id": str(membership.department_id) if membership.department_id else None,
        "job_title": membership.job_title,
    }


async def reset_user_password(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    membership_id: uuid.UUID,
    new_password: str,
    actor_id: uuid.UUID,
    scope_department_id: uuid.UUID | None = None,
) -> int:
    """Administrator-approved reset: set a temporary password and revoke sessions."""
    membership = await session.get(TenantMembership, membership_id)
    if membership is None or membership.tenant_id != tenant_id:
        raise LookupError("Membership not found in tenant")
    if scope_department_id is not None and membership.department_id != scope_department_id:
        raise LookupError("Membership not found in tenant")
    credential = (
        await session.execute(select(UserCredential).where(UserCredential.user_id == membership.user_id))
    ).scalars().first()
    if credential is None:
        raise LookupError("Credential not found")
    credential.password_hash = hash_password(new_password)
    credential.password_changed_at = datetime.now(timezone.utc)
    credential.must_change_password = True
    revoked = await revoke_all_for_membership(session, membership_id)
    await record_audit(
        session,
        tenant_id=tenant_id,
        action_code="identity.user.password_reset",
        actor_id=actor_id,
        resource_type="user",
        resource_id=membership.user_id,
        details={"revoked_sessions": revoked},
    )
    return revoked


async def tenant_user_stats(session: AsyncSession) -> dict:
    """Tenant-scoped user statistics (counts only, never cross-tenant)."""
    statuses = dict(
        (await session.execute(select(TenantMembership.status, func.count()).group_by(TenantMembership.status))).all()
    )
    with_roles = (
        await session.execute(
            select(func.count(func.distinct(TenantMembershipRole.membership_id))).where(
                TenantMembershipRole.status == "active"
            )
        )
    ).scalar_one()
    total = sum(statuses.values())
    return {
        "total": total,
        "active": statuses.get("active", 0),
        "invited": statuses.get("invited", 0),
        "suspended": statuses.get("suspended", 0),
        "removed": statuses.get("removed", 0),
        "with_roles": with_roles,
    }


async def set_role_permissions(
    session: AsyncSession,
    *,
    tenant_id: uuid.UUID,
    role_id: uuid.UUID,
    permission_ids: list[uuid.UUID],
    actor_id: uuid.UUID,
) -> list[uuid.UUID]:
    """Make a role's permission set exactly `permission_ids` (system roles are locked)."""
    role = await session.get(Role, role_id)
    if role is None or role.tenant_id != tenant_id:
        raise LookupError("Role not found in tenant")
    if role.is_system:
        raise ValueError("System roles cannot be modified")
    wanted = set(permission_ids)
    if wanted:
        valid = set(
            (await session.execute(select(Permission.id).where(Permission.id.in_(wanted)))).scalars().all()
        )
        if valid != wanted:
            raise ValueError("Unknown permission")
    existing = set(
        (await session.execute(select(RolePermission.permission_id).where(RolePermission.role_id == role_id))).scalars().all()
    )
    for permission_id in existing - wanted:
        await session.execute(
            delete(RolePermission).where(
                RolePermission.role_id == role_id, RolePermission.permission_id == permission_id
            )
        )
    for permission_id in wanted - existing:
        session.add(
            RolePermission(
                tenant_id=tenant_id, role_id=role_id, permission_id=permission_id, created_by=actor_id
            )
        )
    await session.flush()
    await record_audit(
        session,
        tenant_id=tenant_id,
        action_code="identity.role.permissions_updated",
        actor_id=actor_id,
        resource_type="role",
        resource_id=role_id,
        details={"permission_ids": [str(item) for item in sorted(wanted)]},
    )
    return sorted(wanted)


async def get_role(session: AsyncSession, *, tenant_id: uuid.UUID, role_id: uuid.UUID) -> tuple[Role, list[uuid.UUID]]:
    """One role with its granted permission ids (tenant-scoped)."""
    role = await session.get(Role, role_id)
    if role is None or role.tenant_id != tenant_id:
        raise LookupError("Role not found in tenant")
    granted = list(
        (
            await session.execute(select(RolePermission.permission_id).where(RolePermission.role_id == role_id))
        ).scalars().all()
    )
    return role, granted


async def list_invitations(
    session: AsyncSession, *, status_value: str | None = "pending", limit: int = 100, offset: int = 0
) -> list[TenantInvitation]:
    """Invitations for this tenant, pending by default."""
    query = (
        select(TenantInvitation)
        .order_by(TenantInvitation.created_at.desc(), TenantInvitation.id.desc())
        .limit(limit)
        .offset(offset)
    )
    if status_value:
        query = query.where(TenantInvitation.status == status_value)
    return list((await session.execute(query)).scalars().all())


async def revoke_invitation(
    session: AsyncSession, *, tenant_id: uuid.UUID, invitation_id: uuid.UUID, actor_id: uuid.UUID
) -> TenantInvitation:
    """Cancel a pending invitation (the token stops working)."""
    invitation = await session.get(TenantInvitation, invitation_id)
    if invitation is None or invitation.tenant_id != tenant_id:
        raise LookupError("Invitation not found")
    if invitation.status != "pending":
        raise ValueError("Invitation is not pending")
    invitation.status = "revoked"
    await session.flush()
    await record_audit(
        session,
        tenant_id=tenant_id,
        action_code="identity.invitation.revoked",
        actor_id=actor_id,
        resource_type="tenant_invitation",
        resource_id=invitation.id,
        details={"email": invitation.email},
    )
    return invitation
