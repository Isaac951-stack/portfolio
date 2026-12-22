from datetime import datetime, timezone

from flask import Blueprint, abort, current_app, flash, redirect, render_template, send_from_directory, session, url_for

from app import db
from app.forms import ContactForm
from app.models import AboutProfile, BlogPost, ContactMessage, Project, Resume, Skill, SiteSettings, SocialLink, TimelineEntry

public_bp = Blueprint("public", __name__)


def homepage_data(form):
    projects = Project.query.filter_by(published=True).order_by(Project.featured.desc(), Project.created_at.desc()).all()
    posts = BlogPost.query.filter_by(status="published").order_by(BlogPost.published_at.desc()).limit(3).all()
    skills = Skill.query.order_by(Skill.sort_order, Skill.name).all()
    about = AboutProfile.query.first()
    timeline = TimelineEntry.query.order_by(TimelineEntry.sort_order, TimelineEntry.id.desc()).all()
    socials = SocialLink.query.order_by(SocialLink.sort_order, SocialLink.platform).all()
    return {
        "projects": projects, "posts": posts, "skills": skills,
        "about": about, "timeline": timeline, "socials": socials, "form": form,
        "resume": Resume.query.order_by(Resume.uploaded_at.desc()).first(),
    }


@public_bp.get("/")
def home():
    return render_template("public/home.html", **homepage_data(ContactForm()))


@public_bp.get("/blog/<slug>")
def blog_detail(slug):
    post = BlogPost.query.filter_by(slug=slug, status="published").first_or_404()
    return render_template("public/blog_detail.html", post=post)


@public_bp.get("/projects/<slug>")
def project_detail(slug):
    project = Project.query.filter_by(slug=slug, published=True).first_or_404()
    return render_template("public/project_detail.html", project=project)


@public_bp.get("/resume")
def download_resume():
    resume = Resume.query.order_by(Resume.uploaded_at.desc()).first()
    if not resume:
        abort(404)
    return send_from_directory(
        current_app.config["UPLOAD_FOLDER"],
        resume.filename, as_attachment=True, download_name=resume.original_name,
    )


@public_bp.post("/contact")
def contact():
    form = ContactForm()
    if not form.validate_on_submit():
        return render_template("public/home.html", **homepage_data(form)), 400
    if form.website.data:
        return redirect(url_for("public.home", _anchor="contact"))
    now = datetime.now(timezone.utc).timestamp()
    last_sent = session.get("last_contact_submission", 0)
    if now - last_sent < 20:
        flash("Please wait a moment before sending another message.", "warning")
        return redirect(url_for("public.home") + "#contact")
    message = ContactMessage(
        name=form.name.data.strip(),
        email=form.email.data.strip(),
        subject=form.subject.data.strip(),
        message=form.message.data.strip(),
    )
    db.session.add(message)
    db.session.commit()
    session["last_contact_submission"] = now
    flash("Thanks for reaching out. Your message has been received.", "success")
    return redirect(url_for("public.home") + "#contact")
