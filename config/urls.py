"""
Root URL configuration.
Each domain app owns its own urls.py; this file only wires up top-level prefixes.
"""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView

urlpatterns = [
    path("admin/", admin.site.urls),

    # Auth & account management
    path("api/auth/", include("apps.accounts.urls")),

    # API schema / docs
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),

    # Future phases will add:
    # path("api/students/", include("apps.students.urls")),
    # path("api/skills/", include("apps.students.skills_urls")),
    # path("api/companies/", include("apps.companies.urls")),
    # path("api/placements/", include("apps.placements.urls")),
    # path("api/notifications/", include("apps.notifications.urls")),
    # path("api/assessments/", include("apps.assessments.urls")),
    # path("api/practice/", include("apps.practice.urls")),
    # path("api/coding/", include("apps.practice.coding_urls")),
    # path("api/skill-gap/", include("apps.recommendations.skill_gap_urls")),
    # path("api/recommendations/", include("apps.recommendations.urls")),
    # path("api/resume/", include("apps.resume.urls")),
    # path("api/interviews/", include("apps.interviews.urls")),
    # path("api/ai/", include("apps.ai_assistant.urls")),
    # path("api/roadmap/", include("apps.roadmap.urls")),
    # path("api/gamification/", include("apps.gamification.urls")),
    # path("api/analytics/", include("apps.analytics.urls")),
    # path("api/admin/", include("apps.analytics.admin_urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
