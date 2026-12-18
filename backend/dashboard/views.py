from rest_framework.views import APIView

from common.responses import success_response
from companies.permissions import HasActiveCompanyMembership
from .services import dashboard_summary


class DashboardView(APIView):
    permission_classes = [HasActiveCompanyMembership]

    def get(self, request):
        return success_response(dashboard_summary(request.active_company))
