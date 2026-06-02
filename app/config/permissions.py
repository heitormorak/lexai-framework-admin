"""Role-based access for Framework module views (admin / partner / public)."""

from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.exceptions import PermissionDenied


def get_user_role(user):
    if not user.is_authenticated:
        return None
    if user.is_superuser or user.is_staff:
        return "admin"
    from apps.queries.models import UserProfile

    try:
        return user.profile.role
    except UserProfile.DoesNotExist:
        return "public"


def user_is_admin(user):
    return get_user_role(user) == "admin"


def user_is_partner_or_admin(user):
    role = get_user_role(user)
    return role in ("admin", "partner")


class PartnerOrStaffMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Dashboard, impact report, consultation log — partner + admin."""

    def test_func(self):
        return user_is_partner_or_admin(self.request.user)


class AdminStaffMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Source management — admin (staff/superuser) only."""

    def test_func(self):
        return user_is_admin(self.request.user)


def partner_or_staff_required(view_func):
    from django.contrib.auth.decorators import login_required

    @login_required
    def wrapper(request, *args, **kwargs):
        if not user_is_partner_or_admin(request.user):
            raise PermissionDenied
        return view_func(request, *args, **kwargs)

    return wrapper


def admin_staff_required(view_func):
    from django.contrib.auth.decorators import login_required

    @login_required
    def wrapper(request, *args, **kwargs):
        if not user_is_admin(request.user):
            raise PermissionDenied
        return view_func(request, *args, **kwargs)

    return wrapper
