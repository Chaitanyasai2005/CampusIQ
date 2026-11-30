"""Login forms. Flask-WTF adds CSRF protection to every form automatically."""
from flask_wtf import FlaskForm
from wtforms import PasswordField, StringField, SubmitField
from wtforms.validators import DataRequired, Length


class _LoginForm(FlaskForm):
    password = PasswordField(
        "Password", validators=[DataRequired(), Length(max=128)]
    )
    submit = SubmitField("Log in")


class AdminLoginForm(_LoginForm):
    identifier = StringField(
        "Username or email", validators=[DataRequired(), Length(max=120)]
    )


class TeacherLoginForm(_LoginForm):
    identifier = StringField(
        "Teacher ID", validators=[DataRequired(), Length(max=20)]
    )


class StudentLoginForm(_LoginForm):
    identifier = StringField(
        "Roll number", validators=[DataRequired(), Length(max=20)]
    )
