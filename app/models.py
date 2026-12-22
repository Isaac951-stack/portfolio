from datetime import datetime, timezone

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from app import db, login_manager


def utcnow():
    return datetime.now(timezone.utc)


class AdminUser(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(AdminUser, int(user_id))


class SiteSettings(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    website_name = db.Column(db.String(120), nullable=False, default="Your Portfolio")
    personal_name = db.Column(db.String(120), nullable=False, default="Your Name")
    professional_title = db.Column(db.String(180), nullable=False, default="Full-stack developer")
    introduction = db.Column(db.Text, nullable=False, default="I build thoughtful digital products and reliable web experiences.")
    hero_banner = db.Column(db.String(255))
    hero_image = db.Column(db.String(255))
    logo = db.Column(db.String(255))
    favicon = db.Column(db.String(255))
    email = db.Column(db.String(255), default="")
    phone = db.Column(db.String(80), default="")
    location = db.Column(db.String(180), default="")
    footer_text = db.Column(db.String(255), default="Designed and built with care.")
    copyright_text = db.Column(db.String(255), default="")
    primary_color = db.Column(db.String(7), default="#635bff")
    secondary_color = db.Column(db.String(7), default="#101828")
    accent_color = db.Column(db.String(7), default="#16b8a6")
    background_color = db.Column(db.String(7), default="#f7f8fc")
    text_color = db.Column(db.String(7), default="#202938")
    section_color = db.Column(db.String(7), default="#ffffff")
    font_family = db.Column(db.String(120), default="Inter, system-ui, sans-serif")
    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class AboutProfile(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    biography = db.Column(db.Text, nullable=False, default="")
    professional_intro = db.Column(db.Text, nullable=False, default="")
    profile_image = db.Column(db.String(255))
    interests = db.Column(db.Text, default="")
    career_goals = db.Column(db.Text, default="")
    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class TimelineEntry(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    kind = db.Column(db.String(20), nullable=False)
    title = db.Column(db.String(180), nullable=False)
    organization = db.Column(db.String(180), nullable=False)
    description = db.Column(db.Text, default="")
    start_date = db.Column(db.String(40), default="")
    end_date = db.Column(db.String(40), default="")
    sort_order = db.Column(db.Integer, default=0)


class Skill(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(100), default="Development")
    percentage = db.Column(db.Integer, nullable=False, default=75)
    color = db.Column(db.String(7), default="#635bff")
    icon = db.Column(db.String(100), default="fa-solid fa-code")
    description = db.Column(db.String(255), default="")
    sort_order = db.Column(db.Integer, default=0)


class Project(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(180), nullable=False)
    slug = db.Column(db.String(200), unique=True, nullable=False)
    description = db.Column(db.Text, nullable=False)
    thumbnail = db.Column(db.String(255))
    technologies = db.Column(db.String(500), default="")
    github_url = db.Column(db.String(500), default="")
    live_url = db.Column(db.String(500), default="")
    category = db.Column(db.String(100), default="Web")
    completion_date = db.Column(db.Date)
    featured = db.Column(db.Boolean, default=False, nullable=False)
    published = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    images = db.relationship("ProjectImage", backref="project", cascade="all, delete-orphan", order_by="ProjectImage.id")


class ProjectImage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey("project.id", ondelete="CASCADE"), nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    alt_text = db.Column(db.String(180), default="")


class BlogCategory(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    slug = db.Column(db.String(120), unique=True, nullable=False)
    posts = db.relationship("BlogPost", backref="category", lazy=True)


class BlogPost(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    slug = db.Column(db.String(220), unique=True, nullable=False)
    summary = db.Column(db.String(500), nullable=False)
    content = db.Column(db.Text, nullable=False)
    author = db.Column(db.String(120), nullable=False, default="Admin")
    image = db.Column(db.String(255))
    category_id = db.Column(db.Integer, db.ForeignKey("blog_category.id", ondelete="SET NULL"))
    tags = db.Column(db.String(500), default="")
    status = db.Column(db.String(20), nullable=False, default="draft")
    published_at = db.Column(db.DateTime(timezone=True))
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class Resume(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(255), nullable=False)
    original_name = db.Column(db.String(255), nullable=False)
    uploaded_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)


class ContactMessage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), nullable=False)
    subject = db.Column(db.String(180), nullable=False)
    message = db.Column(db.Text, nullable=False)
    is_read = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)


class SocialLink(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    platform = db.Column(db.String(80), nullable=False)
    url = db.Column(db.String(500), nullable=False)
    icon = db.Column(db.String(100), default="fa-solid fa-link")
    sort_order = db.Column(db.Integer, default=0)
