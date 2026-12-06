from django.contrib import admin
from django.urls import path, include

from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularSwaggerView,
)

from .views import health_check


urlpatterns = [
    path("admin/", admin.site.urls),

    path("api/health/", health_check),

    path("api/usuarios/", include("apps.usuarios.urls")),

        path(
        "api/projetos/<int:projeto_id>/atividades/",
        include("apps.atividades.urls")
    ),

    path("api/atividades/", include("apps.atividades.urls")),

    path("api/entregas/", include("apps.entregas.urls")),

    path("api/dashboard/", include("apps.dashboard.urls")),

    path("api-auth/", include("rest_framework.urls")),

    path(
        "api/schema/",
        SpectacularAPIView.as_view(),
        name="schema"
    ),

    path(
        "api/docs/",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="swagger-ui"
    ),
]