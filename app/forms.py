from flask_wtf import FlaskForm
from flask_wtf.file import FileAllowed, FileField
from wtforms import BooleanField, IntegerField, PasswordField, SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Email, EqualTo, Length, NumberRange, Optional, Regexp, URL


class LoginForm(FlaskForm):
    username = StringField("Username", validators=[DataRequired(), Length(max=80)])
    password = PasswordField("Password", validators=[DataRequired()])
    remember = BooleanField("Remember me")
    submit = SubmitField("Sign in")


class SettingsForm(FlaskForm):
    website_name = StringField("Website name", validators=[DataRequired(), Length(max=120)])
    personal_name = StringField("Personal name", validators=[DataRequired(), Length(max=120)])
    professional_title = StringField("Professional title", validators=[DataRequired(), Length(max=180)])
    introduction = TextAreaField("Hero introduction", validators=[DataRequired(), Length(max=1000)])
    email = StringField("Contact email", validators=[Optional(), Email(), Length(max=255)])
    phone = StringField("Phone", validators=[Optional(), Length(max=80)])
    location = StringField("Location", validators=[Optional(), Length(max=180)])
    footer_text = StringField("Footer text", validators=[Optional(), Length(max=255)])
    copyright_text = StringField("Copyright", validators=[Optional(), Length(max=255)])
    primary_color = StringField("Primary color", validators=[DataRequired(), Length(min=7, max=7)])
    secondary_color = StringField("Secondary color", validators=[DataRequired(), Length(min=7, max=7)])
    accent_color = StringField("Accent color", validators=[DataRequired(), Length(min=7, max=7)])
    background_color = StringField("Background color", validators=[DataRequired(), Length(min=7, max=7)])
    text_color = StringField("Text color", validators=[DataRequired(), Length(min=7, max=7)])
    section_color = StringField("Section background", validators=[DataRequired(), Length(min=7, max=7)])
    font_family = StringField("Font stack", validators=[DataRequired(), Length(max=120), Regexp(r"^[A-Za-z0-9 ,'-]+$", message="Use a comma-separated font stack.")])
    logo_file = FileField("Logo", validators=[FileAllowed(["png", "jpg", "jpeg", "webp"], "Choose a supported image.")])
    favicon_file = FileField("Favicon", validators=[FileAllowed(["png", "jpg", "jpeg", "webp"], "Choose a supported image.")])
    banner_file = FileField("Hero banner", validators=[FileAllowed(["png", "jpg", "jpeg", "webp"], "Choose an image.")])
    hero_file = FileField("Hero portrait", validators=[FileAllowed(["png", "jpg", "jpeg", "webp"], "Choose an image.")])
    submit = SubmitField("Save website settings")


class AboutForm(FlaskForm):
    biography = TextAreaField("Biography", validators=[Optional(), Length(max=6000)])
    professional_intro = TextAreaField("Professional introduction", validators=[Optional(), Length(max=3000)])
    interests = TextAreaField("Interests", validators=[Optional(), Length(max=2000)])
    career_goals = TextAreaField("Career goals", validators=[Optional(), Length(max=2000)])
    profile_file = FileField("About portrait", validators=[FileAllowed(["png", "jpg", "jpeg", "webp"], "Choose an image.")])
    submit = SubmitField("Save about section")


class SkillForm(FlaskForm):
    name = StringField("Name", validators=[DataRequired(), Length(max=100)])
    category = StringField("Category", validators=[DataRequired(), Length(max=100)])
    percentage = IntegerField("Proficiency", validators=[DataRequired(), NumberRange(min=0, max=100)])
    color = StringField("Color", validators=[DataRequired(), Regexp(r"^#[0-9a-fA-F]{6}$", message="Use a six-digit hex color such as #635bff.")])
    icon = StringField("Icon class", validators=[Optional(), Length(max=100)])
    description = StringField("Description", validators=[Optional(), Length(max=255)])
    sort_order = IntegerField("Display order", validators=[Optional(), NumberRange(min=0, max=9999)])
    submit = SubmitField("Save skill")


class ProjectForm(FlaskForm):
    title = StringField("Title", validators=[DataRequired(), Length(max=180)])
    description = TextAreaField("Description", validators=[DataRequired(), Length(max=6000)])
    technologies = StringField("Technologies (comma separated)", validators=[Optional(), Length(max=500)])
    github_url = StringField("GitHub URL", validators=[Optional(), URL(), Length(max=500)])
    live_url = StringField("Live demo URL", validators=[Optional(), URL(), Length(max=500)])
    category = StringField("Category", validators=[DataRequired(), Length(max=100)])
    completion_date = StringField("Completion date (YYYY-MM-DD)", validators=[Optional()])
    featured = BooleanField("Featured")
    published = BooleanField("Published")
    thumbnail_file = FileField("Thumbnail", validators=[FileAllowed(["png", "jpg", "jpeg", "webp"], "Choose an image.")])
    gallery_files = FileField("Additional images", validators=[FileAllowed(["png", "jpg", "jpeg", "webp"], "Choose images.")])
    submit = SubmitField("Save project")


class BlogForm(FlaskForm):
    title = StringField("Title", validators=[DataRequired(), Length(max=200)])
    summary = TextAreaField("Summary", validators=[DataRequired(), Length(max=500)])
    content = TextAreaField("Article (plain text)", validators=[DataRequired(), Length(max=30000)])
    author = StringField("Author", validators=[DataRequired(), Length(max=120)])
    category_name = StringField("Category", validators=[Optional(), Length(max=100)])
    tags = StringField("Tags (comma separated)", validators=[Optional(), Length(max=500)])
    status = SelectField("Status", choices=[("draft", "Draft"), ("published", "Published")], validators=[DataRequired()])
    image_file = FileField("Featured image", validators=[FileAllowed(["png", "jpg", "jpeg", "webp"], "Choose an image.")])
    submit = SubmitField("Save post")


class TimelineForm(FlaskForm):
    kind = SelectField("Type", choices=[("education", "Education"), ("experience", "Experience")], validators=[DataRequired()])
    title = StringField("Title", validators=[DataRequired(), Length(max=180)])
    organization = StringField("Organization", validators=[DataRequired(), Length(max=180)])
    description = TextAreaField("Description", validators=[Optional(), Length(max=3000)])
    start_date = StringField("Start date", validators=[Optional(), Length(max=40)])
    end_date = StringField("End date", validators=[Optional(), Length(max=40)])
    sort_order = IntegerField("Display order", validators=[Optional(), NumberRange(min=0, max=9999)])
    submit = SubmitField("Save timeline entry")


class SocialForm(FlaskForm):
    platform = StringField("Platform", validators=[DataRequired(), Length(max=80)])
    url = StringField("URL", validators=[DataRequired(), URL(), Length(max=500)])
    icon = StringField("Icon class", validators=[Optional(), Length(max=100)])
    sort_order = IntegerField("Display order", validators=[Optional(), NumberRange(min=0, max=9999)])
    submit = SubmitField("Save social link")


class ContactForm(FlaskForm):
    name = StringField("Name", validators=[DataRequired(), Length(min=2, max=120)])
    email = StringField("Email", validators=[DataRequired(), Email(), Length(max=255)])
    subject = StringField("Subject", validators=[DataRequired(), Length(min=3, max=180)])
    message = TextAreaField("Message", validators=[DataRequired(), Length(min=10, max=5000)])
    website = StringField("Leave this field empty", validators=[Optional()])
    submit = SubmitField("Send message")


class PasswordForm(FlaskForm):
    current_password = PasswordField("Current password", validators=[DataRequired()])
    new_password = PasswordField("New password", validators=[DataRequired(), Length(min=12, max=128)])
    confirm_password = PasswordField("Confirm new password", validators=[DataRequired(), EqualTo("new_password")])
    submit = SubmitField("Update password")


class ResumeForm(FlaskForm):
    resume_file = FileField("CV / Resume PDF", validators=[DataRequired(), FileAllowed(["pdf"], "Only PDF files are allowed.")])
    submit = SubmitField("Upload PDF")
