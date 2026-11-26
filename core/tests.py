from django.test import Client, TestCase

from .models import Project, User


class WorkflowTests(TestCase):
    def setUp(self):
        self.a = User.objects.create_user(
            email="a@example.com", password="test-password-123", name="Аня", surname="А"
        )
        self.b = User.objects.create_user(
            email="b@example.com", password="test-password-123", name="Борис", surname="Б"
        )
        self.project = Project.objects.create(name="Проект А", owner=self.a)

    def test_registration_and_login(self):
        response = self.client.post(
            "/users/register/",
            {
                "name": "Вера",
                "surname": "В",
                "email": "v@example.com",
                "password": "long-password-123",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(User.objects.get(email="v@example.com").check_password("long-password-123"))
        self.assertEqual(
            self.client.post(
                "/users/login/", {"email": "v@example.com", "password": "long-password-123"}
            ).status_code,
            302,
        )

    def test_project_access_participation_and_favorites(self):
        self.client.force_login(self.b)
        self.assertEqual(self.client.get(f"/projects/{self.project.pk}/edit").status_code, 403)
        self.assertEqual(
            self.client.post(f"/projects/{self.project.pk}/complete/").status_code, 403
        )
        self.assertEqual(
            self.client.post(f"/projects/{self.project.pk}/toggle-participate/").json()[
                "participant"
            ],
            True,
        )
        self.assertEqual(
            self.client.post(f"/projects/{self.project.pk}/toggle-favorite/").status_code, 200
        )
        self.assertContains(self.client.get("/projects/favorites"), "Проект А")
        self.assertContains(
            self.client.get("/users/list?filter=owners-of-favorite-projects"), "Аня"
        )
        self.client.force_login(self.a)
        self.assertEqual(
            self.client.post(f"/projects/{self.project.pk}/complete/").status_code, 200
        )
        self.client.force_login(self.b)
        self.assertEqual(
            self.client.post(f"/projects/{self.project.pk}/toggle-participate/").status_code, 403
        )

    def test_pages_and_pagination(self):
        for i in range(13):
            Project.objects.create(name=f"Проект {i}", owner=self.a)
        response = self.client.get("/projects/list")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["projects"]), 12)
        self.assertEqual(len(self.client.get("/projects/list?page=2").context["projects"]), 2)
        self.assertEqual(self.client.get(f"/users/{self.a.pk}/").status_code, 200)
        self.assertEqual(self.client.get(f"/projects/{self.project.pk}/").status_code, 200)

    def test_csrf_cookie_on_project_pages(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.a)
        self.assertIn("csrftoken", client.get("/projects/list").cookies)
        self.assertEqual(client.post(f"/projects/{self.project.pk}/complete/").status_code, 403)

    def test_creation_adds_author_and_accepts_trailing_slash(self):
        self.client.force_login(self.a)
        response = self.client.post(
            "/projects/create-project/",
            {
                "name": "Новый проект",
                "description": "",
                "github_url": "",
                "status": "open",
            },
        )
        self.assertEqual(response.status_code, 302)
        project = Project.objects.get(name="Новый проект")
        self.assertTrue(project.participants.filter(pk=self.a.pk).exists())
        self.assertEqual(self.client.get("/users/list/").status_code, 200)
        self.assertEqual(self.client.get("/projects/list/").status_code, 200)

    def test_profile_validates_phone_github_and_email(self):
        self.a.phone = "+79991234567"
        self.a.save()
        self.client.force_login(self.b)
        data = {
            "name": "Борис",
            "surname": "Б",
            "email": self.b.email,
            "phone": "89991234567",
            "github_url": "https://example.com/test",
        }
        response = self.client.post("/users/edit-profile/", data)
        self.assertEqual(response.status_code, 200)
        self.assertIn("phone", response.context["form"].errors)
        self.assertIn("github_url", response.context["form"].errors)
        data.update(phone="89991112233", github_url="https://github.com/test")
        self.assertEqual(self.client.post("/users/edit-profile/", data).status_code, 302)
        self.b.refresh_from_db()
        self.assertEqual(self.b.phone, "+79991112233")
        data["email"] = self.a.email.upper()
        self.assertIn(
            "email", self.client.post("/users/edit-profile/", data).context["form"].errors
        )

    def test_four_user_filters(self):
        self.client.force_login(self.a)
        other = Project.objects.create(name="Проект Б", owner=self.b)
        other.favorites.add(self.a)
        other.participants.add(self.a)
        self.project.favorites.add(self.b)
        self.project.participants.add(self.b)
        for criterion in (
            "owners-of-favorite-projects",
            "owners-of-participating-projects",
            "interested-in-my-projects",
            "participants-of-my-projects",
        ):
            response = self.client.get("/users/list/", {"filter": criterion})
            self.assertEqual(list(response.context["participants"]), [self.b], criterion)

    def test_project_rejects_non_github_url(self):
        self.client.force_login(self.a)
        response = self.client.post(
            "/projects/create-project/",
            {
                "name": "Новый",
                "description": "",
                "status": "open",
                "github_url": "https://github.com.evil.example/repo",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("github_url", response.context["form"].errors)
        self.assertFalse(Project.objects.filter(name="Новый").exists())
