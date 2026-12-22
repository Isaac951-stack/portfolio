import io
import os
import tempfile
import unittest

from app import create_app, db
from app.models import AdminUser, BlogPost, ContactMessage, Project, SiteSettings, Skill


class TestConfig:
    TESTING = True
    SECRET_KEY = "test-only-secret"
    WTF_CSRF_ENABLED = False
    SQLALCHEMY_DATABASE_URI = "sqlite://"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    MAX_CONTENT_LENGTH = 8 * 1024 * 1024


class PortfolioAppTests(unittest.TestCase):
    def setUp(self):
        self.upload_dir = tempfile.mkdtemp(prefix="portfolio-test-")
        TestConfig.UPLOAD_FOLDER = self.upload_dir
        self.app = create_app(TestConfig)
        self.client = self.app.test_client()
        with self.app.app_context():
            db.create_all()
            db.session.add(SiteSettings(personal_name="Test Person", website_name="Test Portfolio"))
            admin = AdminUser(username="admin", email="admin@example.com")
            admin.set_password("a-test-password-long-enough")
            db.session.add(admin)
            db.session.commit()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()
        for name in os.listdir(self.upload_dir):
            os.remove(os.path.join(self.upload_dir, name))
        os.rmdir(self.upload_dir)

    def sign_in(self):
        return self.client.post(
            "/admin/login",
            data={"username": "admin", "password": "a-test-password-long-enough"},
            follow_redirects=True,
        )

    def test_public_home_and_admin_authentication(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Test Person", response.data)
        self.assertEqual(self.client.get("/admin/").status_code, 302)
        self.assertEqual(self.client.get("/admin/login").status_code, 200)

    def test_healthcheck_requires_a_working_database(self):
        response = self.client.get("/healthz")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json, {"status": "ok"})

    def test_authenticated_skill_and_project_crud(self):
        self.sign_in()
        response = self.client.post("/admin/skills/new", data={
            "name": "Flask", "category": "Backend", "percentage": "88",
            "color": "#635bff", "icon": "fa-solid fa-code",
            "description": "Python web development", "sort_order": "1",
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        with self.app.app_context():
            self.assertEqual(Skill.query.one().percentage, 88)

        response = self.client.post("/admin/projects/new", data={
            "title": "Portfolio API", "description": "An API project.",
            "technologies": "Flask, MySQL", "github_url": "", "live_url": "",
            "category": "Backend", "completion_date": "", "featured": "y",
            "published": "y",
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        with self.app.app_context():
            project = Project.query.one()
            self.assertEqual(project.slug, "portfolio-api")
        public_response = self.client.get("/")
        self.assertIn(b"Portfolio API", public_response.data)

    def test_blog_drafts_hidden_and_published_articles_visible(self):
        self.sign_in()
        data = {
            "title": "Draft note", "summary": "A private draft summary.",
            "content": "Draft body content.", "author": "Admin",
            "category_name": "", "tags": "", "status": "draft",
        }
        response = self.client.post("/admin/blog/new", data=data, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        with self.app.app_context():
            self.assertEqual(BlogPost.query.one().status, "draft")
        self.assertEqual(self.client.get("/blog/draft-note").status_code, 404)

        data.update(title="Published note", status="published")
        self.client.post("/admin/blog/new", data=data, follow_redirects=True)
        response = self.client.get("/blog/published-note")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Published note", response.data)

    def test_contact_message_is_saved_and_empty_required_fields_rejected(self):
        invalid = self.client.post("/contact", data={"name": "", "email": "", "subject": "", "message": ""})
        self.assertEqual(invalid.status_code, 400)
        self.client.post("/contact", data={
            "name": "Taylor", "email": "taylor@example.com",
            "subject": "Project inquiry", "message": "I would like to discuss a project.",
            "website": "",
        })
        with self.app.app_context():
            message = ContactMessage.query.one()
            self.assertEqual(message.name, "Taylor")
            self.assertFalse(message.is_read)

    def test_resume_requires_pdf_signature(self):
        self.sign_in()
        response = self.client.post("/admin/resume", data={
            "resume_file": (io.BytesIO(b"not a pdf"), "resume.pdf"),
        }, content_type="multipart/form-data", follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"does not match", response.data)

    def test_valid_resume_becomes_the_public_download(self):
        self.sign_in()
        response = self.client.post("/admin/resume", data={
            "resume_file": (io.BytesIO(b"%PDF-1.4\nportfolio resume"), "latest-cv.pdf"),
        }, content_type="multipart/form-data", follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        download = self.client.get("/resume")
        self.assertEqual(download.status_code, 200)
        self.assertEqual(download.data, b"%PDF-1.4\nportfolio resume")
        self.assertIn("latest-cv.pdf", download.headers["Content-Disposition"])
        download.close()

    def test_site_settings_changes_are_persisted_and_public(self):
        self.sign_in()
        response = self.client.post("/admin/settings", data={
            "website_name": "Taylor Builds",
            "personal_name": "Taylor Example",
            "professional_title": "Software engineer",
            "introduction": "I make useful, accessible software.",
            "email": "taylor@example.com",
            "phone": "555-0100",
            "location": "Remote",
            "footer_text": "Built with care.",
            "copyright_text": "© Taylor",
            "primary_color": "#112233",
            "secondary_color": "#223344",
            "accent_color": "#334455",
            "background_color": "#f0f0f0",
            "text_color": "#101010",
            "section_color": "#ffffff",
            "font_family": "Inter, system-ui, sans-serif",
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        with self.app.app_context():
            self.assertEqual(SiteSettings.query.one().primary_color, "#112233")
        public = self.client.get("/")
        self.assertIn(b"Taylor Example", public.data)
        self.assertIn(b"--primary: #112233", public.data)


if __name__ == "__main__":
    unittest.main()
