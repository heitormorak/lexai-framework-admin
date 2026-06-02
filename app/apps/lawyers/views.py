from django.views.generic import ListView

from config.permissions import AdminStaffMixin
from .models import Lawyer


class LawyerListView(AdminStaffMixin, ListView):
    model = Lawyer
    template_name = "lawyers/lawyer_list.html"
    context_object_name = "lawyers"
    paginate_by = 30

    def get_queryset(self):
        qs = super().get_queryset()
        state = self.request.GET.get("state")
        tier = self.request.GET.get("tier")
        if state:
            qs = qs.filter(state=state.upper())
        if tier:
            qs = qs.filter(tier=tier)
        return qs
