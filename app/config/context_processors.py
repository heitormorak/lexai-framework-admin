from config.permissions import get_user_role


def lexai_nav(request):
    role = get_user_role(request.user) if request.user.is_authenticated else None
    return {
        "lexai_role": role,
        "lexai_is_admin": role == "admin",
        "lexai_is_partner": role == "partner",
    }
