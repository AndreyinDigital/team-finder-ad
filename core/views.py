import json

from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.core.paginator import Paginator
from django.http import HttpResponseBadRequest, HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_POST

from .forms import LoginForm, ProfileForm, ProjectForm, RegisterForm
from .models import Project, Skill, User


def register(request):
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("users:login")
    return render(request, "users/register.html", {"form": form})


def sign_in(request):
    form = LoginForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        login(request, form.user)
        return redirect("/projects/list")
    return render(request, "users/login.html", {"form": form})


@require_POST
def sign_out(request):
    logout(request)
    return redirect("/projects/list")


@login_required
def edit_profile(request):
    form = ProfileForm(request.POST or None, request.FILES or None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("user_detail", pk=request.user.pk)
    return render(request, "users/edit_profile.html", {"form": form, "user": request.user})


@login_required
def change_password(request):
    form = PasswordChangeForm(request.user, request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        update_session_auth_hash(request, user)
        return redirect("user_detail", pk=user.pk)
    return render(request, "users/change_password.html", {"form": form})


def user_detail(request, pk):
    return render(
        request,
        "users/user-details.html",
        {"user": get_object_or_404(User, pk=pk), "all_skills": Skill.objects.order_by("name")},
    )


def user_list(request):
    users = User.objects.filter(is_active=True).order_by("-date_joined", "-pk")
    current = request.GET.get("filter", "")
    if request.user.is_authenticated:
        filters = {
            "owners-of-favorite-projects": {"owned_projects__favorites": request.user},
            "owners-of-participating-projects": {"owned_projects__participants": request.user},
            "interested-in-my-projects": {"favorites__owner": request.user},
            "participants-of-my-projects": {"participating_projects__owner": request.user},
        }
        if current in filters:
            users = users.filter(**filters[current]).distinct()
    skill = request.GET.get("skill", "")
    if skill:
        users = users.filter(skills__name=skill)
    page = Paginator(users, 12).get_page(request.GET.get("page"))
    return render(
        request,
        "users/participants.html",
        {
            "participants": page,
            "page_obj": page,
            "active_filter": current,
            "skills": Skill.objects.order_by("name"),
            "selected_skill": skill,
        },
    )


@ensure_csrf_cookie
def project_list(request):
    projects = Project.objects.filter(status="open").select_related("owner")
    skill = request.GET.get("skill", "")
    if skill:
        projects = projects.filter(skills__name=skill)
    page = Paginator(projects, 12).get_page(request.GET.get("page"))
    return render(
        request,
        "projects/project_list.html",
        {
            "projects": page,
            "page_obj": page,
            "skills": Skill.objects.order_by("name"),
            "selected_skill": skill,
        },
    )


@login_required
def favorites(request):
    page = Paginator(request.user.favorites.all(), 12).get_page(request.GET.get("page"))
    return render(request, "projects/favorite_projects.html", {"projects": page, "page_obj": page})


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
    form = ProjectForm(request.POST or None, instance=project)
    if request.method == "POST" and form.is_valid():
        project = form.save(commit=False)
        project.owner = request.user
        project.save()
        if pk is None:
            project.participants.add(request.user)
        return redirect("project_detail", pk=project.pk)
    return render(request, "projects/create-project.html", {"form": form, "is_edit": bool(pk)})


@login_required
@require_POST
def complete(request, pk):
    project = get_object_or_404(Project, pk=pk)
    if project.owner_id != request.user.id:
        return HttpResponseForbidden()
    project.status = "closed"
    project.save(update_fields=["status"])
    return JsonResponse({"status": "ok"})


@login_required
@require_POST
def toggle_participate(request, pk):
    project = get_object_or_404(Project, pk=pk)
    if project.owner_id == request.user.id or project.status != "open":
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
        list(Skill.objects.filter(name__icontains=q).order_by("name").values("id", "name")[:10]),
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
        if data.get("skill_id"):
            skill = get_object_or_404(Skill, pk=data["skill_id"])
        else:
            name = data.get("name", "").strip()
            if not name or len(name) > 100:
                return HttpResponseBadRequest()
            skill = Skill.objects.filter(name__iexact=name).first() or Skill.objects.create(
                name=name
            )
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
    name = request.POST.get("name", "").strip()
    if not name or len(name) > 100:
        return HttpResponseBadRequest()
    skill = Skill.objects.filter(name__iexact=name).first() or Skill.objects.create(name=name)
    request.user.skills.add(skill)
    return JsonResponse({"id": skill.pk, "name": skill.name})


@login_required
@require_POST
def user_skill_remove(request, skill_id):
    request.user.skills.remove(get_object_or_404(Skill, pk=skill_id))
    return JsonResponse({"status": "ok"})
