import json

from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.core.paginator import Paginator
from django.http import HttpResponseBadRequest, HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_POST

from .constants import FIRST_PAGE, ITEMS_PER_PAGE, SKILL_SEARCH_LIMIT, USER_FILTERS
from .forms import LoginForm, ProfileForm, ProjectForm, RegisterForm, SkillNameForm
from .models import Project, Skill, User


def paginate(queryset, page_number):
    return Paginator(queryset, ITEMS_PER_PAGE).get_page(page_number)


def register(request):
    form = RegisterForm(request.POST if request.method == "POST" else None)
    if not form.is_valid():
        return render(request, "users/register.html", {"form": form})
    form.save()
    return redirect("users:login")


def sign_in(request):
    form = LoginForm(request.POST if request.method == "POST" else None)
    if not form.is_valid():
        return render(request, "users/login.html", {"form": form})
    login(request, form.user)
    return redirect("/projects/list")


@require_POST
def sign_out(request):
    logout(request)
    return redirect("/projects/list")


@login_required
def edit_profile(request):
    form = ProfileForm(
        request.POST if request.method == "POST" else None,
        request.FILES if request.method == "POST" else None,
        instance=request.user,
    )
    if not form.is_valid():
        return render(
            request, "users/edit_profile.html", {"form": form, "user": request.user}
        )
    form.save()
    return redirect("user_detail", pk=request.user.pk)


@login_required
def change_password(request):
    form = PasswordChangeForm(
        request.user, request.POST if request.method == "POST" else None
    )
    if not form.is_valid():
        return render(request, "users/change_password.html", {"form": form})
    user = form.save()
    update_session_auth_hash(request, user)
    return redirect("user_detail", pk=user.pk)


def user_detail(request, pk):
    return render(
        request,
        "users/user-details.html",
        {"user": get_object_or_404(User, pk=pk), "all_skills": Skill.objects.all()},
    )


def user_list(request):
    users = User.objects.filter(is_active=True)
    current = request.GET.get("filter", "")
    if request.user.is_authenticated and current in USER_FILTERS:
        lookup, _ = USER_FILTERS[current]
        users = users.filter(**{lookup: request.user}).distinct()
    skill = request.GET.get("skill", "")
    if skill:
        users = users.filter(skills__name=skill)
    page = paginate(users, request.GET.get("page", FIRST_PAGE))
    return render(
        request,
        "users/participants.html",
        {
            "participants": page,
            "page_obj": page,
            "active_filter": current,
            "user_filters": [(key, label) for key, (_, label) in USER_FILTERS.items()],
            "skills": Skill.objects.all(),
            "selected_skill": skill,
        },
    )


@ensure_csrf_cookie
def project_list(request):
    projects = Project.objects.filter(status=Project.Status.OPEN).select_related(
        "owner"
    )
    skill = request.GET.get("skill", "")
    if skill:
        projects = projects.filter(skills__name=skill)
    page = paginate(projects, request.GET.get("page", FIRST_PAGE))
    return render(
        request,
        "projects/project_list.html",
        {
            "projects": page,
            "page_obj": page,
            "skills": Skill.objects.all(),
            "selected_skill": skill,
        },
    )


@login_required
def favorites(request):
    page = paginate(request.user.favorites.all(), request.GET.get("page", FIRST_PAGE))
    return render(
        request, "projects/favorite_projects.html", {"projects": page, "page_obj": page}
    )


@ensure_csrf_cookie
def project_detail(request, pk):
    return render(
        request,
        "projects/project-details.html",
        {"project": get_object_or_404(Project.objects.select_related("owner"), pk=pk)},
    )


@login_required
def project_form(request, pk=None):
    project = get_object_or_404(Project, pk=pk) if pk else None
    if project and project.owner_id != request.user.id:
        return HttpResponseForbidden()
    form = ProjectForm(
        request.POST if request.method == "POST" else None, instance=project
    )
    if not form.is_valid():
        return render(
            request, "projects/create-project.html", {"form": form, "is_edit": bool(pk)}
        )
    project = form.save(commit=False)
    project.owner = request.user
    project.save()
    if pk is None:
        project.participants.add(request.user)
    return redirect("project_detail", pk=project.pk)


@login_required
@require_POST
def complete(request, pk):
    project = get_object_or_404(Project, pk=pk)
    if project.owner_id != request.user.id:
        return HttpResponseForbidden()
    project.status = Project.Status.CLOSED
    project.save(update_fields=["status"])
    return JsonResponse({"status": "ok"})


@login_required
@require_POST
def toggle_participate(request, pk):
    project = get_object_or_404(Project, pk=pk)
    if project.owner_id == request.user.id or not project.is_open:
        return HttpResponseForbidden()
    exists = project.participants.filter(pk=request.user.pk).exists()
    if exists:
        project.participants.remove(request.user)
    else:
        project.participants.add(request.user)
    return JsonResponse({"status": "ok", "participant": not exists})


@login_required
@require_POST
def toggle_favorite(request, pk):
    project = get_object_or_404(Project, pk=pk)
    exists = project.favorites.filter(pk=request.user.pk).exists()
    if exists:
        project.favorites.remove(request.user)
    else:
        project.favorites.add(request.user)
    return JsonResponse({"status": "ok", "favorite": not exists})


def skill_search(request):
    q = request.GET.get("q", "").strip()
    return JsonResponse(
        list(
            Skill.objects.filter(name__icontains=q).values("id", "name")[
                :SKILL_SEARCH_LIMIT
            ]
        ),
        safe=False,
    )


@login_required
@require_POST
def skill_add(request, pk):
    project = get_object_or_404(Project, pk=pk)
    if project.owner_id != request.user.pk:
        return HttpResponseForbidden()
    try:
        data = json.loads(request.body)
        if not isinstance(data, dict):
            return HttpResponseBadRequest()
        if data.get("skill_id"):
            skill = get_object_or_404(Skill, pk=data["skill_id"])
        else:
            if not isinstance(data.get("name"), str):
                return HttpResponseBadRequest()
            form = SkillNameForm(data)
            if not form.is_valid():
                return HttpResponseBadRequest()
            skill = form.get_or_create_skill()
    except (ValueError, TypeError):
        return HttpResponseBadRequest()
    project.skills.add(skill)
    return JsonResponse({"id": skill.id, "name": skill.name})


@login_required
@require_POST
def skill_remove(request, pk, skill_id):
    project = get_object_or_404(Project, pk=pk)
    if project.owner_id != request.user.pk:
        return HttpResponseForbidden()
    project.skills.remove(get_object_or_404(Skill, pk=skill_id))
    return JsonResponse({"status": "ok"})


@login_required
@require_POST
def user_skill_add(request):
    form = SkillNameForm(request.POST)
    if not form.is_valid():
        return HttpResponseBadRequest()
    skill = form.get_or_create_skill()
    request.user.skills.add(skill)
    return JsonResponse({"id": skill.pk, "name": skill.name})


@login_required
@require_POST
def user_skill_remove(request, skill_id):
    request.user.skills.remove(get_object_or_404(Skill, pk=skill_id))
    return JsonResponse({"status": "ok"})
