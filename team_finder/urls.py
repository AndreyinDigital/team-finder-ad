from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.shortcuts import redirect
from django.urls import include, path, re_path

from core import views

user_patterns = (
    [
        path("register/", views.register, name="register"),
        path("login/", views.sign_in, name="login"),
        path("logout/", views.sign_out, name="logout"),
    ],
    "users",
)
urlpatterns = [
    path("", lambda request: redirect("/projects/list")),
    path("admin/", admin.site.urls),
    path("users/", include(user_patterns)),
    path("users/skills/add/", views.user_skill_add),
    path("users/skills/<int:skill_id>/remove/", views.user_skill_remove),
    re_path(r"^users/list/?$", views.user_list, name="user_list"),
    path("users/edit-profile/", views.edit_profile),
    path("users/change-password/", views.change_password),
    path("users/<int:pk>/", views.user_detail, name="user_detail"),
    re_path(r"^projects/list/?$", views.project_list, name="project_list"),
    re_path(r"^projects/favorites/?$", views.favorites),
    re_path(r"^projects/create-project/?$", views.project_form),
    path("projects/skills/", views.skill_search),
    path("projects/<int:pk>/", views.project_detail, name="project_detail"),
    re_path(r"^projects/(?P<pk>[0-9]+)/edit/?$", views.project_form),
    path("projects/<int:pk>/complete/", views.complete),
    path("projects/<int:pk>/toggle-participate/", views.toggle_participate),
    path("projects/<int:pk>/toggle-favorite/", views.toggle_favorite),
    path("projects/<int:pk>/skills/add/", views.skill_add),
    path("projects/<int:pk>/skills/<int:skill_id>/remove/", views.skill_remove),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
