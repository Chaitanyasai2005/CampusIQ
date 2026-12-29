"""College registration form with validation."""

from flask_wtf import FlaskForm
from wtforms import (
    StringField,
    PasswordField,
    SubmitField,
    TextAreaField,
)
from wtforms.validators import (
    DataRequired,
    Email,
    EqualTo,
    Length,
    Optional,
    Regexp,
    ValidationError,
)

from app.models.user import validate_password_strength


def strong_password(form, field):
    """Apply the same password policy used by User accounts."""
    try:
        validate_password_strength(field.data)
    except ValueError as exc:
        raise ValidationError(str(exc))


class CollegeRegistrationForm(FlaskForm):

    # College information
    college_name = StringField(
        "College Name",
        validators=[
            DataRequired(),
            Length(min=3, max=180),
        ],
    )

    institution_type = StringField(
        "Institution Type",
        validators=[Optional(), Length(max=80)],
    )

    affiliation = StringField(
        "Affiliation",
        validators=[Optional(), Length(max=180)],
    )

    college_email = StringField(
        "Official College Email",
        validators=[
            DataRequired(),
            Email(),
            Length(max=120),
        ],
    )

    phone = StringField(
        "Contact Number",
        validators=[
            Optional(),
            Length(max=30),
        ],
    )

    address = TextAreaField(
        "College Address",
        validators=[Optional(), Length(max=255)],
    )

    website = StringField(
        "College Website",
        validators=[Optional(), Length(max=255)],
    )

    # Primary administrator information
    admin_username = StringField(
        "Administrator Username",
        validators=[
            DataRequired(),
            Length(min=3, max=64),
            Regexp(
                r"^[a-zA-Z0-9_.-]+$",
                message="Use only letters, numbers, dots, underscores or hyphens.",
            ),
        ],
    )

    admin_full_name = StringField(
        "Administrator Full Name",
        validators=[
            DataRequired(),
            Length(max=120),
        ],
    )

    admin_email = StringField(
        "Administrator Email",
        validators=[
            DataRequired(),
            Email(),
            Length(max=120),
        ],
    )

    password = PasswordField(
        "Password",
        validators=[
            DataRequired(),
            Length(max=128),
            strong_password,
        ],
    )

    confirm_password = PasswordField(
        "Confirm Password",
        validators=[
            DataRequired(),
            EqualTo("password", message="Passwords do not match."),
        ],
    )

    submit = SubmitField("Submit Registration")