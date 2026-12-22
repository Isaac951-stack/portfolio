import re
from datetime import date, datetime, timezone
from functools import wraps

from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, fresh_login_required
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from werkzeug.utils import secure_filename

from app import db
from app.forms import AboutForm, BlogForm, PasswordForm, ProjectForm, ResumeForm, SettingsForm, SkillForm, SocialForm, TimelineForm
from app.models import AboutProfile, AdminUser, BlogCategory, BlogPost, ContactMessage, Project, ProjectImage, Resume, Skill, SiteSettings, SocialLink, TimelineEntry
from app.uploads import remove_upload, save_upload

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def admin_required(view):
    @wraps(view)
    @fresh_login_required
    def wrapped(*args, **kwargs):
        return view(*args, **kwargs)
    return wrapped


def persist_or_flash(success_text):
    try:
        db.session.commit()
        flash(success_text, "success")
        return True
    except IntegrityError:
        db.session.rollback()
        flash("That value conflicts with an existing record. Please choose a unique value.", "danger")
    except SQLAlchemyError:
        db.session.rollback()
        current_app.logger.exception("Database operation failed")
        flash("The database could not save your changes. Please try again.", "danger")
    return False


def slugify(text):
    value = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return value or "item"


def unique_slug(model, title, current_id=None):
    base = slugify(title)
    candidate, suffix = base, 2
    with db.session.no_autoflush:
        while model.query.filter(model.slug == candidate, model.id != (current_id or 0)).first():
            candidate = "{}-{}".format(base, suffix)
            suffix += 1
    return candidate


def set_image(instance, field_name, file_storage):
    if not file_storage or not file_storage.filename:
        return None
    filename = save_upload(file_storage, {"png", "jpg", "jpeg", "webp"})
    old_filename = getattr(instance, field_name)
    setattr(instance, field_name, filename)
    return filename, old_filename


def finish_image_updates(updates, saved):
    for update in updates:
        if not update:
            continue
        new_filename, old_filename = update
        remove_upload(old_filename if saved else new_filename)


@admin_bp.get("/")
@admin_required
def dashboard():
    stats = {
        "projects": Project.query.count(),
        "published_projects": Project.query.filter_by(published=True).count(),
        "posts": BlogPost.query.count(),
        "published_posts": BlogPost.query.filter_by(status="published").count(),
        "skills": Skill.query.count(),
        "messages": ContactMessage.query.count(),
        "unread": ContactMessage.query.filter_by(is_read=False).count(),
    }
    recent_messages = ContactMessage.query.order_by(ContactMessage.created_at.desc()).limit(5).all()
    return render_template("admin/dashboard.html", stats=stats, recent_messages=recent_messages)


@admin_bp.route("/settings", methods=["GET", "POST"])
@admin_required
def settings():
    settings_record = SiteSettings.query.first()
    if not settings_record:
        settings_record = SiteSettings()
        db.session.add(settings_record)
        db.session.commit()
    form = SettingsForm(obj=settings_record)
    if form.validate_on_submit():
        color_fields = ("primary_color", "secondary_color", "accent_color", "background_color", "text_color", "section_color")
        if any(not re.fullmatch(r"#[0-9a-fA-F]{6}", getattr(form, name).data) for name in color_fields):
            flash("Colors must be six-digit hexadecimal values such as #635bff.", "danger")
            return render_template("admin/form.html", title="Website settings", form=form, section="settings")
        for field in ("website_name", "personal_name", "professional_title", "introduction", "email", "phone", "location", "footer_text", "copyright_text", *color_fields, "font_family"):
            setattr(settings_record, field, getattr(form, field).data.strip())
        image_updates = []
        try:
            image_updates.extend([
                set_image(settings_record, "logo", form.logo_file.data),
                set_image(settings_record, "favicon", form.favicon_file.data),
                set_image(settings_record, "hero_banner", form.banner_file.data),
                set_image(settings_record, "hero_image", form.hero_file.data),
            ])
            saved = persist_or_flash("Website settings updated.")
            finish_image_updates(image_updates, saved)
        except ValueError as error:
            db.session.rollback()
            finish_image_updates(image_updates, False)
            flash(str(error), "danger")
        return redirect(url_for("admin.settings"))
    return render_template("admin/form.html", title="Website settings", form=form, section="settings", record=settings_record)


@admin_bp.route("/about", methods=["GET", "POST"])
@admin_required
def about():
    profile = AboutProfile.query.first()
    if not profile:
        profile = AboutProfile()
        db.session.add(profile)
        db.session.commit()
    form = AboutForm(obj=profile)
    entries = TimelineEntry.query.order_by(TimelineEntry.sort_order, TimelineEntry.id.desc()).all()
    if form.validate_on_submit():
        for field in ("biography", "professional_intro", "interests", "career_goals"):
            setattr(profile, field, getattr(form, field).data or "")
        image_updates = []
        try:
            image_updates.append(set_image(profile, "profile_image", form.profile_file.data))
            saved = persist_or_flash("About section updated.")
            finish_image_updates(image_updates, saved)
        except ValueError as error:
            db.session.rollback()
            finish_image_updates(image_updates, False)
            flash(str(error), "danger")
        return redirect(url_for("admin.about"))
    return render_template("admin/about.html", form=form, entries=entries, profile=profile, title="About section")


@admin_bp.route("/timeline/new", methods=["GET", "POST"])
@admin_bp.route("/timeline/<int:entry_id>/edit", methods=["GET", "POST"])
@admin_required
def timeline_form(entry_id=None):
    entry = db.session.get(TimelineEntry, entry_id) if entry_id else None
    if entry_id and not entry:
        abort(404)
    form = TimelineForm(obj=entry)
    if form.validate_on_submit():
        if entry is None:
            entry = TimelineEntry()
            db.session.add(entry)
        for field in ("kind", "title", "organization", "description", "start_date", "end_date", "sort_order"):
            value = getattr(form, field).data
            setattr(entry, field, value if value is not None else (0 if field == "sort_order" else ""))
        persist_or_flash("Timeline entry saved.")
        return redirect(url_for("admin.about"))
    return render_template("admin/form.html", title="Edit timeline entry" if entry else "Add timeline entry", form=form, section="about")


@admin_bp.post("/timeline/<int:entry_id>/delete")
@admin_required
def timeline_delete(entry_id):
    entry = db.session.get(TimelineEntry, entry_id) or abort(404)
    db.session.delete(entry)
    persist_or_flash("Timeline entry deleted.")
    return redirect(url_for("admin.about"))


@admin_bp.get("/skills")
@admin_required
def skills():
    return render_template("admin/list.html", title="Skills", section="skills", items=Skill.query.order_by(Skill.sort_order, Skill.name).all())


@admin_bp.route("/skills/new", methods=["GET", "POST"])
@admin_bp.route("/skills/<int:item_id>/edit", methods=["GET", "POST"])
@admin_required
def skill_form(item_id=None):
    item = db.session.get(Skill, item_id) if item_id else None
    if item_id and not item:
        abort(404)
    form = SkillForm(obj=item)
    if form.validate_on_submit():
        if item is None:
            item = Skill()
            db.session.add(item)
        for field in ("name", "category", "percentage", "color", "icon", "description", "sort_order"):
            value = getattr(form, field).data
            setattr(item, field, value if value is not None else (0 if field == "sort_order" else ""))
        persist_or_flash("Skill saved.")
        return redirect(url_for("admin.skills"))
    return render_template("admin/form.html", title="Edit skill" if item else "Add skill", form=form, section="skills")


@admin_bp.post("/skills/<int:item_id>/delete")
@admin_required
def skill_delete(item_id):
    item = db.session.get(Skill, item_id) or abort(404)
    db.session.delete(item)
    persist_or_flash("Skill deleted.")
    return redirect(url_for("admin.skills"))


@admin_bp.get("/projects")
@admin_required
def projects():
    return render_template("admin/list.html", title="Projects", section="projects", items=Project.query.order_by(Project.created_at.desc()).all())


@admin_bp.route("/projects/new", methods=["GET", "POST"])
@admin_bp.route("/projects/<int:item_id>/edit", methods=["GET", "POST"])
@admin_required
def project_form(item_id=None):
    item = db.session.get(Project, item_id) if item_id else None
    if item_id and not item:
        abort(404)
    form = ProjectForm(obj=item)
    if item and request.method == "GET":
        form.completion_date.data = item.completion_date.isoformat() if item.completion_date else ""
    if form.validate_on_submit():
        try:
            completion_date = date.fromisoformat(form.completion_date.data) if form.completion_date.data else None
        except ValueError:
            flash("Use a valid completion date in YYYY-MM-DD format.", "danger")
            return render_template("admin/form.html", title="Edit project" if item else "Add project", form=form, section="projects", record=item), 400
        image_updates = []
        gallery_uploads = []
        try:
            if item is None:
                item = Project()
                db.session.add(item)
            item.title = form.title.data.strip()
            item.slug = unique_slug(Project, item.title, item.id)
            item.description = form.description.data.strip()
            item.technologies = form.technologies.data or ""
            item.github_url = form.github_url.data or ""
            item.live_url = form.live_url.data or ""
            item.category = form.category.data.strip()
            item.featured = form.featured.data
            item.published = form.published.data
            item.completion_date = completion_date
            image_updates.append(set_image(item, "thumbnail", form.thumbnail_file.data))
            if item.id:
                db.session.flush()
            files = request.files.getlist("gallery_files")
            for file_storage in files:
                if file_storage and file_storage.filename:
                    filename = save_upload(file_storage, {"png", "jpg", "jpeg", "webp"})
                    gallery_uploads.append(filename)
                    item.images.append(ProjectImage(filename=filename, alt_text=item.title))
            saved = persist_or_flash("Project saved.")
            finish_image_updates(image_updates, saved)
            if not saved:
                for filename in gallery_uploads:
                    remove_upload(filename)
        except ValueError as error:
            db.session.rollback()
            finish_image_updates(image_updates, False)
            for filename in gallery_uploads:
                remove_upload(filename)
            flash(str(error), "danger")
        return redirect(url_for("admin.projects"))
    return render_template("admin/form.html", title="Edit project" if item else "Add project", form=form, section="projects", record=item)


@admin_bp.post("/projects/<int:item_id>/delete")
@admin_required
def project_delete(item_id):
    item = db.session.get(Project, item_id) or abort(404)
    filenames = [item.thumbnail] + [image.filename for image in item.images]
    db.session.delete(item)
    if persist_or_flash("Project and its image records deleted."):
        for filename in filenames:
            remove_upload(filename)
    return redirect(url_for("admin.projects"))


@admin_bp.post("/projects/<int:item_id>/images/<int:image_id>/delete")
@admin_required
def project_image_delete(item_id, image_id):
    image = ProjectImage.query.filter_by(id=image_id, project_id=item_id).first_or_404()
    filename = image.filename
    db.session.delete(image)
    if persist_or_flash("Project image deleted."):
        remove_upload(filename)
    return redirect(url_for("admin.project_form", item_id=item_id))


@admin_bp.get("/blog")
@admin_required
def blog():
    return render_template("admin/list.html", title="Blog posts", section="blog", items=BlogPost.query.order_by(BlogPost.created_at.desc()).all())


@admin_bp.route("/blog/new", methods=["GET", "POST"])
@admin_bp.route("/blog/<int:item_id>/edit", methods=["GET", "POST"])
@admin_required
def blog_form(item_id=None):
    item = db.session.get(BlogPost, item_id) if item_id else None
    if item_id and not item:
        abort(404)
    form = BlogForm(obj=item)
    if item and request.method == "GET":
        form.category_name.data = item.category.name if item.category else ""
    if form.validate_on_submit():
        image_updates = []
        try:
            if item is None:
                item = BlogPost()
                db.session.add(item)
            item.title = form.title.data.strip()
            item.slug = unique_slug(BlogPost, item.title, item.id)
            item.summary = form.summary.data.strip()
            item.content = form.content.data
            item.author = form.author.data.strip()
            item.tags = form.tags.data or ""
            item.status = form.status.data
            item.published_at = item.published_at or datetime.now(timezone.utc) if item.status == "published" else None
            category_name = (form.category_name.data or "").strip()
            if category_name:
                category_slug = unique_slug(BlogCategory, category_name)
                category = BlogCategory.query.filter_by(name=category_name).first()
                if category is None:
                    category = BlogCategory(name=category_name, slug=category_slug)
                    db.session.add(category)
                    db.session.flush()
                item.category = category
            else:
                item.category = None
            image_updates.append(set_image(item, "image", form.image_file.data))
            saved = persist_or_flash("Blog post saved.")
            finish_image_updates(image_updates, saved)
        except ValueError as error:
            db.session.rollback()
            finish_image_updates(image_updates, False)
            flash(str(error), "danger")
        return redirect(url_for("admin.blog"))
    return render_template("admin/form.html", title="Edit blog post" if item else "New blog post", form=form, section="blog", record=item)


@admin_bp.post("/blog/<int:item_id>/delete")
@admin_required
def blog_delete(item_id):
    item = db.session.get(BlogPost, item_id) or abort(404)
    filename = item.image
    db.session.delete(item)
    if persist_or_flash("Blog post deleted."):
        remove_upload(filename)
    return redirect(url_for("admin.blog"))


@admin_bp.route("/resume", methods=["GET", "POST"])
@admin_required
def resume():
    form = ResumeForm()
    current_resume = Resume.query.order_by(Resume.uploaded_at.desc()).first()
    if form.validate_on_submit():
        upload = form.resume_file.data
        try:
            if not upload or not upload.filename.lower().endswith(".pdf"):
                raise ValueError("Only PDF files are allowed.")
            filename = save_upload(upload, {"pdf"})
            old_records = Resume.query.all()
            old_filenames = [record.filename for record in old_records]
            for record in old_records:
                db.session.delete(record)
            db.session.add(Resume(filename=filename, original_name=secure_filename(upload.filename) or "resume.pdf"))
            if persist_or_flash("CV uploaded and activated."):
                for old_filename in old_filenames:
                    remove_upload(old_filename)
            else:
                remove_upload(filename)
        except ValueError as error:
            flash(str(error), "danger")
        return redirect(url_for("admin.resume"))
    return render_template("admin/resume.html", form=form, current_resume=current_resume, title="CV / Resume")


@admin_bp.post("/resume/delete")
@admin_required
def resume_delete():
    records = Resume.query.all()
    for record in records:
        filename = record.filename
        db.session.delete(record)
        if persist_or_flash("CV deleted."):
            remove_upload(filename)
    return redirect(url_for("admin.resume"))


@admin_bp.get("/messages")
@admin_required
def messages():
    items = ContactMessage.query.order_by(ContactMessage.created_at.desc()).all()
    return render_template("admin/list.html", title="Contact messages", section="messages", items=items)


@admin_bp.get("/messages/<int:item_id>")
@admin_required
def message_detail(item_id):
    item = db.session.get(ContactMessage, item_id) or abort(404)
    if not item.is_read:
        item.is_read = True
        db.session.commit()
    return render_template("admin/message.html", item=item, title="Contact message")


@admin_bp.post("/messages/<int:item_id>/toggle")
@admin_required
def message_toggle(item_id):
    item = db.session.get(ContactMessage, item_id) or abort(404)
    item.is_read = not item.is_read
    persist_or_flash("Message marked {}.".format("read" if item.is_read else "unread"))
    return redirect(request.referrer or url_for("admin.messages"))


@admin_bp.post("/messages/<int:item_id>/delete")
@admin_required
def message_delete(item_id):
    item = db.session.get(ContactMessage, item_id) or abort(404)
    db.session.delete(item)
    persist_or_flash("Message deleted.")
    return redirect(url_for("admin.messages"))


@admin_bp.get("/social")
@admin_required
def social():
    return render_template("admin/list.html", title="Social links", section="social", items=SocialLink.query.order_by(SocialLink.sort_order, SocialLink.platform).all())


@admin_bp.route("/social/new", methods=["GET", "POST"])
@admin_bp.route("/social/<int:item_id>/edit", methods=["GET", "POST"])
@admin_required
def social_form(item_id=None):
    item = db.session.get(SocialLink, item_id) if item_id else None
    if item_id and not item:
        abort(404)
    form = SocialForm(obj=item)
    if form.validate_on_submit():
        if item is None:
            item = SocialLink()
            db.session.add(item)
        for field in ("platform", "url", "icon", "sort_order"):
            value = getattr(form, field).data
            setattr(item, field, value if value is not None else (0 if field == "sort_order" else ""))
        persist_or_flash("Social link saved.")
        return redirect(url_for("admin.social"))
    return render_template("admin/form.html", title="Edit social link" if item else "Add social link", form=form, section="social")


@admin_bp.post("/social/<int:item_id>/delete")
@admin_required
def social_delete(item_id):
    item = db.session.get(SocialLink, item_id) or abort(404)
    db.session.delete(item)
    persist_or_flash("Social link deleted.")
    return redirect(url_for("admin.social"))


@admin_bp.route("/account", methods=["GET", "POST"])
@admin_required
def account():
    form = PasswordForm()
    if form.validate_on_submit():
        user = db.session.get(AdminUser, current_user.id)
        if not user.check_password(form.current_password.data):
            flash("Current password is incorrect.", "danger")
        else:
            user.set_password(form.new_password.data)
            if persist_or_flash("Password updated. Sign in again with your new password."):
                from flask_login import logout_user
                logout_user()
                return redirect(url_for("auth.login"))
    return render_template("admin/form.html", title="Account settings", form=form, section="account")
